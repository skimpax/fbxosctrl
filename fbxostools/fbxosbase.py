#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import hmac
import json
import os
import sys
from time import sleep

import requests
from zeroconf import Zeroconf

FBXOSCTRL_VERSION = "2.4.6.afer92.mjbright"

__author__ = "Christophe Lherieau (aka skimpax)"
__copyright__ = "Copyright 2019, Christophe Lherieau"
__credits__ = []
__license__ = "GPL"
__version__ = FBXOSCTRL_VERSION
__maintainer__ = "skimpax"
__email__ = "skimpax@gmail.com"
__status__ = "Production"


g_log_enabled = False
g_test_conf_path = '/home/alain/scripts/fbxosctrl/'

########################################################################
# Nothing expected to be modified below this line... unless bugs fix ;-)
########################################################################


def log(what):
    """Logger function"""
    global g_log_enabled
    if g_log_enabled:
        print(what)


def enable_log(is_enabled):
    """Update log state"""
    global g_log_enabled
    g_log_enabled = is_enabled


def fbx_question_yn(question):
    result = False
    answer = None
    while answer not in ("y", "n", "Y", "N", "o", "O"):
        answer = input("{} (Y/N): ".format(question))
        if answer in ("y", "Y", "o", "O"):
            result = True
        elif answer in ("n", "N"):
            result = False
    return result


class FbxException(Exception):
    """Exception for FreeboxOS domain"""

    def __init__(self, reason):
        self.reason = reason

    def __str__(self):
        return self.reason


# Return code definitions
RC_OK = 0
RC_WIFI_OFF = 0
RC_WIFI_ON = 1

# Descriptor of this app presented to FreeboxOS server to be granted
g_app_desc = {
    "app_id": "fr.freebox.fbxosctrl",
    "app_name": "Skimpax FbxOSCtrl",
    "app_version": "2.0.0",
    "device_name": "FbxOS Client"
}


class FbxConfiguration:
    """Configuration/registration management"""

    def __init__(self, app_desc):
        """Constructor"""
        self._app_desc = app_desc
        self._addr_file = 'fbxosctrl_addressing.txt'
        self._reg_file = 'fbxosctrl_registration.txt'
        self._addr_params = None
        self._reg_params = None
        self._resp_as_json = False
        self._resp_archive = False
        self._resp_save = False
        self._resp_restore = False
        self._conf_path = '.'
        self._db_file = 'fbxosctrl.db'
        self._db = None

    @property
    def freebox_address(self):
        url = '{}://{}:{}'.format(
            self._addr_params['protocol'],
            self._addr_params['api_domain'],
            self._addr_params['port'])
        return url

    @property
    def app_desc(self):
        return self._app_desc

    @property
    def reg_file(self):
        return self._reg_file

    @reg_file.setter
    def reg_file(self, reg_file):
        self._reg_file = reg_file

    @property
    def db_file(self):
        return self._db_file

    @db_file.setter
    def db_file(self, db_file):
        self._db_file = db_file

    @property
    def reg_params(self):
        return self._reg_params

    @reg_params.setter
    def reg_params(self, reg_params):
        self._reg_params = reg_params
        self._save_registration_params()

    @property
    def resp_as_json(self):
        return self._resp_as_json

    @resp_as_json.setter
    def resp_as_json(self, resp_as_json):
        self._resp_as_json = resp_as_json

    @property
    def resp_archive(self):
        return self._resp_archive

    @resp_archive.setter
    def resp_archive(self, resp_archive):
        self._resp_archive = resp_archive

    @property
    def resp_save(self):
        return self._resp_save

    @resp_save.setter
    def resp_save(self, resp_save):
        self._resp_save = resp_save

    @property
    def resp_restore(self):
        return self._resp_restore

    @resp_restore.setter
    def resp_restore(self, resp_restore):
        self._resp_restore = resp_restore

    @property
    def conf_path(self):
        return self._conf_path

    @property
    def db(self):
        return self._db

    @conf_path.setter
    def conf_path(self, conf_path):
        log('>>> conf_path: {}'.format(conf_path))
        if conf_path.endswith('/'):
            conf_path = conf_path[:-1]
        self._conf_path = conf_path
        self._addr_file = self._conf_path + '/' + self._addr_file
        self._reg_file = self._conf_path + '/' + self._reg_file
        self._db_file = self._conf_path + '/' + self._db_file

    def load(self, want_regapp):
        """Load configuration params"""
        log('>>> load')
        try:
            from fbxosdb import FbxDbLite
        except ImportError:
            from fbxostools.fbxosdb import FbxDbLite
        self._db = FbxDbLite(self._db_file)
        self._load_addressing_params()
        self._load_registration_params()

        if self._reg_params is None:
            if not want_regapp:
                print(
                    'No registration params found in directory: {}'.format(
                        self._conf_path
                    )
                )
                print(
                    "You should launch 'fbxosctrl --regapp' once to register "
                    "to the Freebox Server first."
                )
                sys.exit(0)
        else:
            url = self.freebox_address
            if not self.resp_as_json:
                print('Freebox Server is accessible via: {}'.format(url))
            self._create_db_file()

    def has_registration_params(self):
        """Indicate whether registration params look initialized"""
        log('>>> has_registration_params')
        return bool(
            self._reg_params
            and (self._reg_params.get('track_id') is not None)
            and (self._reg_params.get('app_token') != '')
        )

    def api_address(self, api_url=None):
        """Build the full API URL based on the mDNS info"""
        api_version = self._addr_params['api_version']
        if "." in api_version:
            major_api_version = api_version[:2]
        else:
            major_api_version = api_version[:1]

        url = '{freebox_addr}{api_base_url}v{major_api_version}'.format(
            freebox_addr=self.freebox_address,
            api_base_url=self._addr_params['api_base_url'],
            major_api_version=major_api_version)
        if api_url:
            if api_url != '/':
                url += '/'
            url += '{}'.format(api_url)
        return url

    def _fetch_fbx_mdns_info_via_mdns(self):
        print('Querying mDNS about Freebox Server information...')
        info = {}
        try:
            r = Zeroconf()
            serv_info = r.get_service_info(
                '_fbx-api._tcp.local.',
                'Freebox Server._fbx-api._tcp.local.')
            info['api_domain'] = serv_info.properties[b'api_domain'].decode()
            info['https_available'] = (
                serv_info.properties[b'https_available'] == b'1'
            )
            info['https_port'] = int(serv_info.properties[b'https_port'])
            info['api_base_url'] = serv_info.properties[b'api_base_url'].decode()
            info['api_version'] = serv_info.properties[b'api_version'].decode()
            r.close()
        except Exception:
            print('Unable to retrieve configuration, assuming bridged mode')
            d = requests.get("http://freebox.fr")
            data = d.json()
            info['api_domain'] = data['api_domain']
            info['https_available'] = data['https_available']
            info['https_port'] = data['https_port']
            info['api_base_url'] = data['api_base_url']
            info['api_version'] = data['api_version']
        return info

    def _save_registration_params(self):
        """Save registration parameters (app_id/token) to a local file"""
        log('>>> save_registration_params')
        with open(self._reg_file, 'w') as of:
            json.dump(self._reg_params, of, indent=True, sort_keys=True)

    def _load_addressing_params(self):
        """Load existing addressing params or get them via mDNS"""
        if os.path.exists(self._addr_file):
            with open(self._addr_file) as infile:
                self._addr_params = json.load(infile)
                print(f"[file] api_version={self._addr_params['api_version']}")

        elif self._addr_params is None:
            mdns_info = self._fetch_fbx_mdns_info_via_mdns()
            log('Freebox mDNS info: {}'.format(mdns_info))
            self._addr_params = {
                'protocol': 'https' if mdns_info['https_available'] else 'http',
                'api_domain': mdns_info['api_domain'],
                'port': mdns_info['https_port'],
                'api_base_url': mdns_info['api_base_url'],
                'api_version': mdns_info['api_version'],
            }
            print(f"[mdns] api_version={self._addr_params['api_version']}")
            with open(self._addr_file, 'w') as of:
                json.dump(self._addr_params, of, indent=True, sort_keys=True)

    def _load_registration_params(self):
        log('>>> load_registration_params: file: {}'.format(self._reg_file))
        if os.path.exists(self._reg_file):
            with open(self._reg_file) as infile:
                self._reg_params = json.load(infile)

    def _create_db_file(self):
        log('>>> create_db_file: {}'.format(self._db_file))
        try:
            from fbxostools.fbxosdb import FbxDbTable
            from fbxostools.fbxosobj import table_defs
        except ImportError:
            from fbxosdb import FbxDbTable
            from fbxosobj import table_defs

        for tbl in table_defs.keys():
            t_tbl = FbxDbTable(tbl, 'id', table_defs[tbl]['cols_def'])
            self._db.add_table(t_tbl)

        self._db.init_base()
class FbxResponse:
    """Response from Freebox"""

    @staticmethod
    def build(jsonresp):
        """Constructor"""
        return FbxResponse(jsonresp)

    def __init__(self, jsonresp):
        """Constructor"""
        self._resp = json.loads(jsonresp)
        if self._resp.get('success') is None:
            raise FbxException('Mandatory field missing: success')
        elif not isinstance(self._resp.get('success'), bool):
            raise FbxException('Field success must be either true or false')

        if not self._resp['success']:
            if self._resp.get('msg') is None:
                raise FbxException('Mandatory error field missing: msg')
            if self._resp.get('error_code') is None:
                raise FbxException('Mandatory error field missing: error_code')

    @property
    def whole_content(self):
        """Return operation whole response"""
        return self._resp

    @property
    def success(self):
        """Return operation success status"""
        return self._resp.get('success')

    @property
    def result(self):
        """Return operation success result"""
        return self._resp.get('result')

    @property
    def error_msg(self):
        """Return operation error message"""
        return self._resp.get('msg')

    @property
    def error_code(self):
        """Return operation error code"""
        return self._resp.get('error_code')


class FbxHttp:
    """HTTP transporter"""

    def __init__(self, conf):
        """Constructor"""
        self._conf = conf
        self._http_timeout = 30
        self._is_logged_in = False
        self._challenge = None
        self._session_token = None
        self._certificates_file = 'fbxosctrl_certificates.txt'
        self._make_certificate_chain()

    def __del__(self):
        """Logout on deletion"""
        if self._is_logged_in:
            try:
                self._logout()
            except Exception:
                pass

    @property
    def headers(self):
        """Build headers"""
        h = {'Content-type': 'application/json', 'Accept': 'application/json'}
        if self._session_token is not None:
            h['X-Fbx-App-Auth'] = self._session_token
        return h

    def get_do(self, uri, timeout=None, no_login=False):
        """GET request"""
        if not no_login:
            self._login()

        url = self._conf.api_address(uri)
        log('GET url: {}'.format(url))

        r = requests.get(
            url,
            verify=self._certificates_file,
            headers=self.headers,
            timeout=timeout if timeout is not None else self._http_timeout)
        log('GET response: {}'.format(r.text))
        return r

    def get(self, uri, timeout=None, no_login=False):
        """GET request"""
        log(">>> get")
        try_cpt = 0

        while try_cpt < 5:
            try_cpt += 1
            r = self.get_do(uri, timeout=timeout, no_login=no_login)

            if requests.codes.ok != r.status_code:
                if r.status_code == 403:
                    self._logout()
                    sleep(15)
                    self.__init__(self._conf)
                    self._login()
                    print('self._session_token', self._session_token)
                    print('err 403, retry')
                    continue
                raise FbxException(
                    'POST error - http_status: {} {}'.format(
                        r.status_code, r.text
                    )
                )
            break

        if requests.codes.ok != r.status_code:
            raise FbxException(
                'GET error - http_status: {} {}'.format(
                    r.status_code, r.text
                )
            )

        return FbxResponse.build(r.text)

    def put(self, uri, data, timeout=None, no_login=False):
        """PUT request"""
        log(">>> put")
        if not no_login:
            print('LOGGING IN')
            self._login()

        print('LOGGED IN')
        url = self._conf.api_address(uri)
        jdata = json.dumps(data)
        log('PUT url: {} data: {}'.format(url, jdata))

        print('PUT call ...')
        r = requests.put(
            url,
            verify=self._certificates_file,
            data=jdata,
            headers=self.headers,
            timeout=timeout if timeout is not None else self._http_timeout)
        log('PUT response[{}]: {}'.format(r.status_code, r.text))
        print('PUT response[{}]: {}'.format(r.status_code, r.text))

        if requests.codes.ok != r.status_code:
            raise FbxException(
                'PUT error - http_status: {} {}'.format(
                    r.status_code, r.text
                )
            )

        return FbxResponse.build(r.text)

    def post_do(self, uri, data=None, timeout=None, no_login=False):
        if data is None:
            data = {}
        if not no_login:
            self._login()

        url = self._conf.api_address(uri)
        jdata = json.dumps(data)
        log('POST url: {} data: {}'.format(url, jdata))
        print('xxPOST url: {} data: {}'.format(url, jdata))

        r = requests.post(
            url,
            verify=self._certificates_file,
            data=jdata,
            headers=self.headers,
            timeout=timeout if timeout is not None else self._http_timeout)
        log('POST response: {}'.format(r.text))
        return r

    def post(self, uri, data=None, timeout=None, no_login=False):
        """POST request"""
        log(">>> post")
        if data is None:
            data = {}
        try_cpt = 0

        while try_cpt < 5:
            try_cpt += 1
            r = self.post_do(uri, data=data, timeout=timeout, no_login=no_login)
            log('POST response[{}]: {}'.format(r.status_code, r.text))
            print('POST response[{}]: {}'.format(r.status_code, r.text))

            if requests.codes.ok != r.status_code:
                if r.status_code == 403:
                    self._logout()
                    sleep(15)
                    self.__init__(self._conf)
                    self._login()
                    print('self._challenge', self._challenge)
                    print('self._session_token', self._session_token)
                    print('err 403, retry')
                    continue
                raise FbxException(
                    'POST error - http_status: {} {}'.format(
                        r.status_code, r.text
                    )
                )
            break

        if requests.codes.ok != r.status_code:
            raise FbxException(
                'POST error - http_status: {} {}'.format(
                    r.status_code, r.text
                )
            )

        return FbxResponse.build(r.text)

    def delete(self, uri, data=None, timeout=None, no_login=False):
        """DELETE request"""
        log(">>> delete")
        if data is None:
            data = {}
        if not no_login:
            self._login()

        url = self._conf.api_address(uri)
        jdata = json.dumps(data)
        log('DELETE url: {} data: {}'.format(url, jdata))
        print('DELETE url: {} data: {}'.format(url, jdata))

        r = requests.delete(
            url,
            verify=self._certificates_file,
            data=jdata,
            headers=self.headers,
            timeout=timeout if timeout is not None else self._http_timeout)
        log('DELETE response: {}'.format(r.text))

        if requests.codes.ok != r.status_code:
            raise FbxException(
                'POST error - http_status: {} {}'.format(
                    r.status_code, r.text
                )
            )

        return FbxResponse.build(r.text)

    def _login(self):
        """Login to FreeboxOS using API credentials"""
        log(">>> _login")
        if not self._is_logged_in:
            self._session_token = None

            resp = self.get('/login', no_login=True)

            if resp.success:
                if not resp.result.get('logged_in'):
                    self._challenge = resp.result.get('challenge')
            else:
                raise FbxException('Challenge failure: {}'.format(resp))

            app_token = self._conf.reg_params.get('app_token')
            log('challenge: {}, apptoken: {}'.format(self._challenge, app_token))
            password = hmac.new(
                app_token.encode(), self._challenge.encode(), 'sha1'
            ).hexdigest()
            uri = '/login/session/'
            payload = {
                'app_id': self._conf.app_desc.get('app_id'),
                'password': password,
            }
            resp = self.post(uri, payload, no_login=True)

            if resp.success:
                self._session_token = resp.result.get('session_token')
                permissions = resp.result.get('permissions')
                log('Permissions: {}'.format(permissions))
                if not permissions.get('settings'):
                    print(
                        "_login: Warning: permission 'settings' has not been allowed yet"
                        " in FreeboxOS server. This script may fail!"
                    )
            else:
                raise FbxException('Session failure: {}'.format(resp))

            self._is_logged_in = True

    def _logout(self):
        """Logout from FreeboxOS"""
        log(">>> _logout")
        if self._is_logged_in:
            url = self._conf.api_address('/login/logout/')
            resp = self.post(url)
            if not resp.success:
                raise FbxException('Logout failure: {}'.format(resp))
        self._session_token = None
        self._is_logged_in = False

    def _make_certificate_chain(self):
        """Store the certificate chain required for HTTPS"""
        with open(self._certificates_file, 'w') as of:
            of.write(
                # Les certificats RSA et ECC complets peuvent être consultés
                # dans la documentation officielle : https://freebox.fr
            )


class FreeboxOSCtrlBase:
    """Base class"""

    def __init__(self):
        """Constructor"""
        self._conf = FbxConfiguration(g_app_desc)
        self._http = FbxHttp(self._conf)

    @property
    def conf(self):
        return self._conf

    @property
    def srv_auth(self):
        return self._srv_auth

    @property
    def srv_system(self):
        return self._srv_system

    @property
    def srv_connection(self):
        return self._srv_connection

    @property
    def srv_storage(self):
        return self._srv_storage

    @property
    def srv_download(self):
        return self._srv_download

    @property
    def srv_wifi(self):
        return self._srv_wifi

    @property
    def srv_dhcp(self):
        return self._srv_dhcp

    @property
    def srv_call(self):
        return self._srv_call

    @property
    def srv_port(self):
        return self._srv_pfw


def main():
    from fbxosdb import FbxDbTable
    from fbxosobj import FbxContact, FbxContacts, table_defs

    ctrl = FreeboxOSCtrlBase()
    ctrl.conf.conf_path = g_test_conf_path
    ctrl.conf.load(False)
    print(ctrl.conf.db_file)

    def test_fbx_contact():
        print('\nContacts from freebox:')
        contacts = FbxContacts(ctrl)
        for contact in contacts:
            print(contact)
            if 'Hôtel' in contact.display_name:
                to_add = True
                for group in contact.groups:
                    if group.group_id == 134:
                        to_add = False
                if to_add:
                    contact.add_to_group(134)

        print('groups:\n{}'.format(contacts.groups))

        print('\nSave contacts into database:')
        contacts.save_to_db()

        contacts = FbxContacts(ctrl, empty=True)
        t_contacts = FbxDbTable(
            'contact', 'id', table_defs['contact']['cols_def']
        )
        contacts.load_from_db(ctrl, FbxContact, t_contacts)
        print('\nContacts from database:')
        for contact in contacts:
            print(contact)

    test_fbx_contact()
    print('Seems to be ok')
    return 0


if __name__ == '__main__':
    sys.exit(main())
