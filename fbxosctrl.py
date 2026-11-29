#!/usr/bin/env python3
# -*- coding: utf-8 -*-
########################################################################
# Nothing expected to be modified below this line... unless bugs fix ;-)
########################################################################

import argparse
from datetime import timedelta
import os
import sys

import requests
import yaml

from fbxostools.fbxosbase import (
    FbxConfiguration,
    FbxException,
    FbxHttp,
    enable_log,
    fbx_question_yn,
    log,
)
from fbxostools.fbxosdb import FbxDbTable
from fbxostools.fbxosobj import (
    FbxCall,
    FbxCalls,
    FbxContact,
    FbxContacts,
    FbxDhcpDynamicLease,
    FbxDhcpDynamicLeases,
    FbxDhcpDynamicLeasesX,
    FbxDhcpStaticLease,
    FbxDhcpStaticLeases,
    FbxDhcpStaticLeasesX,
    FbxPortForwarding,
    FbxPortForwardings,
    table_defs,
)

FBXOSCTRL_VERSION = "2.4.6.afer92.mjbright"

__author__ = "Christophe Lherieau (aka skimpax)"
__copyright__ = "Copyright 2019, Christophe Lherieau"
__credits__ = []
__license__ = "GPL"
__version__ = FBXOSCTRL_VERSION
__maintainer__ = "skimpax"
__email__ = "skimpax@gmail.com"
__status__ = "Production"


def die(msg):
    sys.stderr.write(f"die: {msg}\n")
    sys.exit(1)


# Return code definitions
RC_OK = 0
RC_WIFI_OFF = 0
RC_WIFI_ON = 1

# Descriptor of this app presented to FreeboxOS server to be granted
g_app_desc = {
    "app_id": "fr.freebox.fbxosctrl",
    "app_name": "Skimpax FbxOSCtrl",
    "app_version": "2.0.0",
    "device_name": "FbxOS Client",
}


class FbxService:
    """Service base class"""

    def __init__(self, http, conf, ctrl=None):
        """Constructor"""
        self._ctrl = ctrl
        self._http = http
        self._conf = conf
        self._cols_def = {}
        self._db_table_name = ""
        self.init()

    def init(self):
        pass


class FbxServiceAuth(FbxService):
    """Authentication domain"""

    def __init__(self, http, conf):
        """Constructor"""
        super().__init__(http, conf)
        self._registered = False

    def is_registered(self):
        """Check that the app is currently registered (granted)"""
        log(">>> is_registered")
        if self._registered:
            return True
        self._registered = self.get_registration_status() == "granted"
        return self._registered

    def get_registration_status(self):
        """Get the current registration status thanks to the track_id"""
        log(">>> get_registration_status")
        if self._conf.has_registration_params():
            uri = "/login/authorize/{}".format(
                self._conf.reg_params.get("track_id")
            )
            resp = self._http.get(uri, no_login=True)
            return resp.result.get("status")
        return "Not registered yet!"

    def get_registration_status_diagnostic(self):
        """Get the current registration status and display diagnostic"""
        log(">>> get_registration_status_diagnostic")
        status = self.get_registration_status()
        track_id = self._conf.reg_params.get("track_id")
        if status == "granted":
            print(
                "This app is already granted on Freebox Server"
                f" (track_id={track_id}). You can now dialog with it."
            )
        elif status == "pending":
            print(
                "This app grant is still pending: user should grant it"
                f" on Freebox Server lcd/touchpad (track_id = {track_id})."
            )
        elif status == "unknown":
            print(
                f"This track_id ({track_id}) is unknown by Freebox Server: "
                "you have to register again to Freebox Server to get a new app_id."
            )
        elif status == "denied":
            print(
                "This app has been denied by user on Freebox Server"
                f" (track_id = {track_id})."
            )
        elif status == "timeout":
            print(
                "Timeout occured for this app_id: you have to register again"
                f" to Freebox Server to get a new app_id (current track_id = {track_id})."
            )
        else:
            print(f"Unexpected response: {status}")
        return status

    def register_app(self):
        """Register this app to FreeboxOS via Freebox Server LCD screen."""
        log(">>> register_app")
        register = True
        if self._conf.has_registration_params():
            status = self.get_registration_status_diagnostic()
            if status == "granted":
                register = False

        if register:
            self._conf._load_addressing_params()
            uri = "/login/authorize/"
            data = self._conf.app_desc
            resp = self._http.post(uri, data=data, no_login=True)

            if resp.success:
                params = {
                    "app_token": resp.result.get("app_token"),
                    "track_id": resp.result.get("track_id"),
                }
                self._conf.reg_params = params
                print(
                    "Now you have to accept this app on your Freebox server:"
                    " take a look on its LCD screen."
                )
                print(
                    input(
                        "Press Enter key once you have accepted on LCD screen: "
                    )
                )
                status = self.get_registration_status_diagnostic()
                print("OK" if status == "granted" else "NOK")
            else:
                print("NOK")

class FbxServiceSystem(FbxService):
    """System domain"""

    def reboot(self):
        """Reboot the freebox server now!"""
        log(">>> reboot")
        uri = "/system/reboot/"
        self._http.post(uri, timeout=3)
        return True

    def get_system_info(self):
        """Retrieve the system info"""
        uri = "/system"
        resp = self._http.get(uri)

        if self._conf.resp_as_json:
            return resp.whole_content

        print("Server info:")
        print(
            " - Model:     {}".format(
                resp.result["model_info"]["pretty_name"]
            )
        )
        print(" - MAC:       {}".format(resp.result["mac"]))
        print(" - Firmware:  {}".format(resp.result["firmware_version"]))
        print(" - Uptime:    {}".format(resp.result["uptime"]))
        print(" - Sensors:")
        for sensor in resp.result["sensors"]:
            unit = "°C" if sensor["id"].startswith("temp_") else ""
            print(
                "   - {:20} {}{}".format(
                    sensor["name"] + ":", sensor["value"], unit
                )
            )
        return True


class FbxServiceConnection(FbxService):
    """Connection domain"""

    @staticmethod
    def rate_to_human_readable(bps):
        """Convert bits per seconds to human readable format"""
        if bps > 1000000:
            return "{:.2f} Mb/s ({:.1f} MB/s)".format(
                bps / 1000000, bps / 1000000 / 8
            )
        elif bps > 1000:
            return "{:.1f} Kb/s ({:.1f} KB/s)".format(
                bps / 1000, bps / 1000 / 8
            )
        elif bps:
            return "{} b/s ({} B/s)".format(bps, bps / 8)
        return "0 b/s (0 B/s)"

    def get_line_ethernet_info(self):
        uri = "/connection"
        resp = self._http.get(uri)

        if self._conf.resp_as_json:
            return resp.whole_content

        print("Ethernet info:")
        print(" - Info:")
        print("   - IPv4:   {}".format(resp.result["ipv4"]))
        print("   - IPv6:   {}".format(resp.result["ipv6"]))
        print("   - Media:  {}".format(resp.result["media"]))
        print("   - State:  {}".format(resp.result["state"]))
        print(" - Down:")
        print(
            "   - Bandwidth:     {}".format(
                FbxServiceConnection.rate_to_human_readable(
                    resp.result["bandwidth_down"]
                )
            )
        )
        print(
            "   - Current rate:  {}".format(
                FbxServiceConnection.rate_to_human_readable(
                    resp.result["rate_down"]
                )
            )
        )
        print(" - Up:")
        print(
            "   - Bandwidth:     {}".format(
                FbxServiceConnection.rate_to_human_readable(
                    resp.result["bandwidth_up"]
                )
            )
        )
        print(
            "   - Current rate:  {}".format(
                FbxServiceConnection.rate_to_human_readable(
                    resp.result["rate_up"]
                )
            )
        )
        return True

    def get_line_media_info(self):
        """Retrieve xDSL or FTTH info"""
        uri = "/connection"
        resp = self._http.get(uri)

        if resp.result["media"] == "ftth":
            return self._get_ftth_info()
        return self._get_xdsl_info()

    def _get_xdsl_info(self):
        """Retrieve the xDSL info"""
        uri = "/connection/xdsl"
        resp = self._http.get(uri)

        if self._conf.resp_as_json:
            return resp.whole_content

        print("xDSL info:")
        print(" - Status:")
        for k, v in resp.result["status"].items():
            print("   - {:13} {}".format(k + ":", v))
        down = resp.result["down"]
        print(" - Down:")
        print(
            "   - Max Rate:     {}".format(
                FbxServiceConnection.rate_to_human_readable(down["rate"] * 1000)
            )
        )
        print("   - Attenuation:  {} dB".format(down["attn_10"] / 10))
        print("   - Noise margin: {} dB".format(down["snr_10"] / 10))
        up = resp.result["up"]
        print(" - Up:")
        print(
            "   - Max Rate:     {}".format(
                FbxServiceConnection.rate_to_human_readable(up["rate"] * 1000)
            )
        )
        print("   - Attenuation:  {} dB".format(up["attn_10"] / 10))
        print("   - Noise margin: {} dB".format(up["snr_10"] / 10))
        return True

    def _get_ftth_info(self):
        """Retrieve the FTTH info"""
        uri = "/connection/ftth"
        resp = self._http.get(uri)

        if self._conf.resp_as_json:
            return resp.whole_content

        print("FTTH info:")
        print(" - SFP Module:")
        print("   - Model:     {}".format(resp.result["sfp_model"]))
        print("   - Vendor     {}".format(resp.result["sfp_vendor"]))
        print("   - Serial:    {}".format(resp.result["sfp_serial"]))
        print(" - Status:")
        print("   - Signal:    {}".format(resp.result["sfp_has_signal"]))
        print("   - Alim:      {}".format(resp.result["sfp_alim_ok"]))
        print(
            "   - Power rep.:{}".format(resp.result["sfp_has_power_report"])
        )
        if not resp.result["link"]:
            print("   - Link:      {}".format(resp.result["link"]))
        else:
            if "sfp_pwr_tx" in resp.result:
                print(" - Link:")
                print(resp.result)
                print(
                    "   - Tx:  {} dB".format(resp.result["sfp_pwr_tx"] / 100)
                )
                print(
                    "   - Rx:  {} dB".format(resp.result["sfp_pwr_rx"] / 100)
                )
        return True


class FbxServiceStorage(FbxService):
    """Storage domain"""

    def get_connected_drives(self):
        """Retrieve the spinning state for drives"""
        uri = "/storage/disk/"
        resp = self._http.get(uri)

        if self._conf.resp_as_json:
            return resp.whole_content

        print("Drives connected :")
        for drive in resp.result:
            model = drive["model"] or "_no_brand_"
            serial = drive["serial"] or "_no_serial_"
            temp = drive["temp"]
            spinning = drive["spinning"]
            print(
                f" - {model} ({serial}) | temp: {temp} | spinning: {spinning}"
            )
        return True

    def get_storage_status(self):
        """Retrieve the storage partitions and spaces"""
        uri = "/storage/disk/"
        resp = self._http.get(uri)

        if self._conf.resp_as_json:
            return resp.whole_content

        print("Storage info:")
        for drive in resp.result:
            model = drive["model"] or "_no_brand_"
            print(f" - {model}")
            for part in drive["partitions"]:
                if part["total_bytes"] > pow(1024, 3):
                    divisor = pow(1024, 3)
                    unit = "Go"
                else:
                    divisor = pow(1024, 2)
                    unit = "Mo"

                total = part["total_bytes"] / divisor
                avail = part["free_bytes"] / divisor
                used = part["used_bytes"] / divisor
                free_percent = (avail * 100 / total) if total > 0 else 0.0

                print(
                    "    #{:15s} :\t".format(part["label"])
                    + "total: {value:4.0f}{unit} |".format(
                        value=total, unit=unit
                    )
                    + " used: {value:4.0f}{unit} |".format(
                        value=used, unit=unit
                    )
                    + " free: {value:4.0f}{unit}".format(
                        value=avail, unit=unit
                    )
                    + " ({value:.1f}{unit} free)".format(
                        value=free_percent, unit="%"
                    )
                )

        return True


class FbxServiceWifi(FbxService):
    """Wifi domain"""

    def get_wifi_config(self):
        """Get the current wifi config"""
        uri = "/wifi/config/"
        return self._http.get(uri)

    def get_wifi_radio_state(self):
        """Get the current status of wifi radio: 1 means ON, 0 means OFF"""
        log(">>> get_wifi_radio_state")
        uri = "/wifi/config/"
        resp = self._http.get(uri)

        if self._conf.resp_as_json:
            return resp.whole_content

        is_on = resp.success and resp.result.get("enabled")
        print("Wifi is {}".format("ON" if is_on else "OFF"))
        return is_on

    def set_wifi_radio_on(self):
        self._set_wifi_radio_state(True)

    def set_wifi_radio_off(self):
        self._set_wifi_radio_state(False)

    def _set_wifi_radio_state(self, set_on):
        """Utility to activate or deactivate wifi radio module"""
        log(">>> set_wifi_radio_state {}".format("ON" if set_on else "OFF"))
        uri = "/wifi/config/"
        data = {"enabled": bool(set_on)}
        timeout = 3 if not set_on else None

        try:
            resp = self._http.put(uri, data=data, timeout=timeout)
        except requests.exceptions.Timeout as exc:
            if not set_on:
                print("Wifi radio is now OFF")
                return 0
            raise exc

        if not resp.success:
            raise FbxException(f"Request failure: {resp}")

        if self._conf.resp_as_json:
            return resp.whole_content

        is_on = resp.result.get("enabled")
        print("Wifi radio is now {}".format("ON" if is_on else "OFF"))
        return is_on

    def get_wifi_planning(self):
        """Get the current status of wifi planning: 1 means ON, 0 means OFF"""
        log(">>> get_wifi_planning")
        uri = "/wifi/planning/"
        resp = self._http.get(uri)

        if self._conf.resp_as_json:
            return resp.whole_content

        is_on = resp.success and resp.result.get("use_planning")
        print("Wifi planning is {}".format("ON" if is_on else "OFF"))
        return is_on

    def set_wifi_planning_on(self):
        self._set_wifi_planning(True)

    def set_wifi_planning_off(self):
        self._set_wifi_planning(False)

    def _set_wifi_planning(self, set_on):
        """Utility to activate or deactivate wifi planning mode"""
        log(">>> set_wifi_planning {}".format("ON" if set_on else "OFF"))
        url = "/wifi/planning/"
        data = {"use_planning": bool(set_on)}

        resp = self._http.put(url, data=data)

        if not resp.success:
            raise FbxException(f"Request failure: {resp}")

        if self._conf.resp_as_json:
            return resp.whole_content

        is_on = resp.result.get("use_planning")
        print("Wifi planning is now {}".format("ON" if is_on else "OFF"))
        return is_on


class FbxServiceDhcp(FbxService):
    """DHCP domain"""

    def init(self):
        pass

    def get_static_leases(self):
        """List the DHCP static leases on going"""
        log(">>> get_static_leases")
        self._dyn_leases = FbxDhcpDynamicLeases(self._ctrl)

        def load_from_archive(svc):
            print(f"pfwd: load_from_archive({svc})")
            st_leases = FbxDhcpStaticLeases(svc._ctrl, empty=True)
            t_st_leases = FbxDbTable(
                "static_lease", "id", table_defs["static_lease"]["cols_def"]
            )
            st_leases.load_from_db(svc._ctrl, FbxDhcpStaticLease, t_st_leases)
            return st_leases

        if self._conf.resp_archive:
            print("archive: calling load_from_archive(self)")
            self._st_leases = load_from_archive(self)
        else:
            print("pfwd: calling FbxDhcpStaticLeasesX(..)")
            self._st_leases = FbxDhcpStaticLeasesX(
                self._ctrl, self._dyn_leases
            )

        if self._conf.resp_restore:
            print("restore: calling load_from_archive(self)")
            self._st_leases_arc = load_from_archive(self)
            print("\nMissing leases")
            for st_lease_arc in self._st_leases_arc:
                st_lease_fbx = self._st_leases.get_by_id(st_lease_arc.mac)
                if st_lease_fbx is None:
                    print(st_lease_arc)
                    if fbx_question_yn("Restore"):
                        data = {
                            "mac": st_lease_arc.mac,
                            "ip": st_lease_arc.ip,
                            "comment": st_lease_arc.comment,
                        }
                        print("Restore", data)
                        url = "/dhcp/static_lease/"
                        resp = self._http.post(url, data=data)
                        if not resp.success:
                            raise FbxException(f"Request failure: {resp}")

            print("\nLeases to update")
            for st_lease_arc in self._st_leases_arc:
                st_lease_fbx = self._st_leases.get_by_id(st_lease_arc.mac)
                if st_lease_fbx is not None:
                    data = {"mac": st_lease_arc.mac}
                    to_restore = False
                    for key in ["ip", "comment"]:
                        if getattr(st_lease_arc, key) != getattr(
                            st_lease_fbx, key
                        ):
                            to_restore = True
                            data[key] = getattr(st_lease_arc, key)
                    if to_restore:
                        print(st_lease_arc)
                        print(st_lease_fbx)
                        print(data)
                        if fbx_question_yn("Update"):
                            print("Update", data)
                            url = f"/dhcp/static_lease/{st_lease_arc.mac}"
                            resp = self._http.put(url, data=data)
                            if not resp.success:
                                raise FbxException(f"Request failure: {resp}")
            return 0

        if self._conf.resp_save:
            self._st_leases.save_to_db()

        if self._conf.resp_as_json and not self._conf.resp_archive:
            return self._st_leases.json

        count = 0
        for st_lease in self._st_leases:
            count += 1
            print(f"{count}# {st_lease}")

        return count > 0

    def get_config(self):
        """Get the current DHCP config"""
        uri = "/dhcp/config/"
        return self._http.get(uri)

    def get_dhcp_leases(self):
        """List the DHCP dynamic leases on going"""
        log(">>> get_dynamic_leases")
        self._st_leases = FbxDhcpStaticLeases(self._ctrl)

        if self._conf.resp_archive:
            self._dyn_leases = FbxDhcpDynamicLeases(self._ctrl, empty=True)
            t_dyn_leases = FbxDbTable(
                "dynamic_lease",
                "mac",
                table_defs["dynamic_lease"]["cols_def"],
            )
            self._dyn_leases.load_from_db(
                self._ctrl, FbxDhcpDynamicLease, t_dyn_leases
            )
        else:
            self._dyn_leases = FbxDhcpDynamicLeasesX(
                self._ctrl, self._st_leases
            )

        if len(self._dyn_leases) == 0:
            print("No DHCP leases")
            return 0

        if not self._conf.resp_as_json:
            print(f"{len(self._dyn_leases)} DHCP leases")

        if self._conf.resp_save:
            self._dyn_leases.save_to_db()

        if self._conf.resp_as_json and not self._conf.resp_archive:
            return self._dyn_leases.json

        tcount = 0
        count = 0

        print("\nList of reachable leases:")
        for dyn_lease in self._dyn_leases:
            if not dyn_lease.reachable:
                continue
            count += 1
            tcount += 1
            print(f"{count}# {dyn_lease}")

        count = 0

        print("\nList of unreachable leases:")
        for dyn_lease in self._dyn_leases:
            if dyn_lease.reachable:
                continue
            count += 1
            tcount += 1
            print(f"{count}# {dyn_lease}")

        return tcount > 0


class FbxServicePortForwarding(FbxService):
    """Port Forwarding"""

    def init(self):
        pass

    def load_from_archive(self):
        print("START FbxServicePortForwarding::load_from_archive(self)")
        pfwds = FbxPortForwardings(self._ctrl, empty=True)
        t_pfwds = FbxDbTable(
            "fw_redir", "id", table_defs["fw_redir"]["cols_def"]
        )
        pfwds.load_from_db(self._ctrl, FbxPortForwarding, t_pfwds)
        print("DONE load_from_archive(...)")
        return pfwds

    def load_yaml(self):
        self.delete_all_port_forwardings()
        yaml_path = self._ctrl.conf.yaml_path
        print(f"load_yaml({yaml_path})")
        with open(yaml_path, "r") as file:
            conf = yaml.safe_load(file)
        print(f"conf: {conf}")
        if "ports" not in conf:
            die("What no ports?")

        for entry in conf["ports"]:
            print(f"entry: {entry}")
            if "wan_port_end" not in entry:
                entry["wan_port_end"] = entry["wan_port_start"]
            defaults = {
                "enabled": True,
                "lan_port": 22,
                "ip_proto": "tcp",
                "src_ip": "0.0.0.0",
            }
            for key, default_val in defaults.items():
                if key not in entry:
                    entry[key] = default_val
            print(f"MODIFIED entry: {entry}")

            data = {
                "enabled": entry["enabled"],
                "comment": entry["comment"],
                "lan_port": entry["lan_port"],
                "wan_port_end": entry["wan_port_end"],
                "wan_port_start": entry["wan_port_start"],
                "lan_ip": entry["lan_ip"],
                "ip_proto": entry["ip_proto"],
                "src_ip": entry["src_ip"],
            }
            print("Create", data)
            url = "/fw/redir/"
            resp = self._http.post(url, data=data)
            if not resp.success:
                raise FbxException(f"Request failure: {resp}")

        return 0

    def delete_all_port_forwardings(self):
        """Delete *all* port forwardings"""
        print("Delete *all* port forwardings")
        if self._conf.resp_archive:
            self._pfwds = self.load_from_archive()
        else:
            self._pfwds = FbxPortForwardings(self._ctrl)

        num_pfwds = len(self._pfwds)
        print(f"Deleting ALL {num_pfwds} port forwardings")
        for pfwd in self._pfwds:
            print(f"DELETE {pfwd.id}# {pfwd}")
            try:
                self.delete_port(pfwd, pfwd.id)
            except Exception:
                pass

        if self._conf.resp_save:
            print("SAVING TO DB")
            self._pfwds = FbxPortForwardings(self._ctrl)
            self._pfwds.save_to_db()

    def disable_all_port_forwardings(self):
        """Disable *all* port forwardings"""
        print("Disable *all* port forwardings")
        self._pfwds = self.load_from_archive()
        if len(self._pfwds) == 0:
            print("No port forwardings")
            return 0

        print("Disabling port forwardings")
        count = 0
        for pfwd in self._pfwds:
            if pfwd.enabled:
                continue
            count += 1
            print(f"DISABLE {count}# {pfwd}")
            self.disable_port(pfwd, count)

        if self._conf.resp_save:
            self._pfwds.save_to_db()

    def enable_all_port_forwardings(self):
        """Enable *all* port forwardings"""
        print("Enable *all* port forwardings")
        self._pfwds = self.load_from_archive()
        if len(self._pfwds) == 0:
            print("No port forwardings")
            return 0

        print("Enabling port forwardings")
        count = 0
        for pfwd in self._pfwds:
            if pfwd.enabled:
                continue
            count += 1
            print(f"ENABLE {count}# {pfwd}")
            self.enable_port(pfwd, count)

        if self._conf.resp_save:
            self._pfwds.save_to_db()

    def delete_port(self, pwd, count):
        url = f"/fw/redir/{count}"
        print(f"DELETE {url}")
        resp = self._http.delete(url)
        if not resp.success:
            raise FbxException(f"Request failure: {resp}")
        return 0

    def disable_port(self, pwd, count):
        data = {"enabled": False}
        url = f"/fw/redir/{count}"
        print(f"PUT {url}: {data}")
        resp = self._http.put(url, data=data)
        if not resp.success:
            raise FbxException(f"Request failure: {resp}")
        return 0

    def enable_port(self, pwd, count):
        data = {"enabled": True}
        url = f"/fw/redir/{count}"
        print(f"PUT {url}: {data}")
        resp = self._http.put(url, data=data)
        if not resp.success:
            raise FbxException(f"Request failure: {resp}")
        return 0

    def add_port_forwardings(self):
        """TODO: Add specific port forwarding"""
        print("TODO: Add specific port forwarding")
        self._pfwds = self.load_from_archive()
        if len(self._pfwds) == 0:
            print("No port forwardings")
            return 0
        if self._conf.resp_save:
            self._pfwds.save_to_db()

    def delete_port_forwardings(self):
        """TODO: Delete specific port forwarding"""
        print("TODO: Delete specific port forwarding")
        self._pfwds = self.load_from_archive()
        if len(self._pfwds) == 0:
            print("No port forwardings")
            return 0
        if self._conf.resp_save:
            self._pfwds.save_to_db()

    def disable_port_forwardings(self):
        """TODO: Disable specific port forwarding"""
        print("TODO: Disable specific port forwarding")
        self._pfwds = self.load_from_archive()
        if len(self._pfwds) == 0:
            print("No port forwardings")
            return 0
        if self._conf.resp_save:
            self._pfwds.save_to_db()

    def enable_port_forwardings(self):
        """TODO: Enable specific port forwarding"""
        print("TODO: Enable specific port forwarding")
        self._pfwds = self.load_from_archive()
        if len(self._pfwds) == 0:
            print("No port forwardings")
            return 0
        if self._conf.resp_save:
            self._pfwds.save_to_db()

    def get_port_forwardings(self):
        """List the port forwardings on going"""
        print("START get_port_forwardings(self)")
        if self._conf.resp_archive:
            print("get_port_forwardings(self): self._conf.resp_archive")
            self._pfwds = self.load_from_archive()
            print(f"FROM archive: num_pfwds={len(self._pfwds)}")
        else:
            self._pfwds = FbxPortForwardings(self._ctrl)
            print(f"FROM Freebox: num_pfwds={len(self._pfwds)}")

        if len(self._pfwds) == 0:
            print("No port forwardings")
            return 0

        if not self._conf.resp_as_json:
            print(f"{len(self._pfwds)} port forwardings")

        if self._conf.resp_restore:
            print("get_port_forwardings(self): self._conf.resp_restore")
            self._pfwds_arc = self.load_from_archive()
            print("\nMissing port forwardings")
            for pwd_arc in self._pfwds_arc:
                print(f"pwd_arc:{pwd_arc}\n")
                pwd_fbx = self._pfwds.get_by_id(pwd_arc.id)
                print(f"pwd_fbx:{pwd_fbx}\n")
                if pwd_fbx is None:
                    print(pwd_arc)
                    if pwd_arc.wan_port_start > 32000:
                        data = {
                            "enabled": pwd_arc.enabled,
                            "comment": pwd_arc.comment,
                            "lan_port": pwd_arc.lan_port,
                            "wan_port_end": pwd_arc.wan_port_end,
                            "wan_port_start": pwd_arc.wan_port_start,
                            "lan_ip": pwd_arc.lan_ip,
                            "ip_proto": pwd_arc.ip_proto,
                            "src_ip": pwd_arc.src_ip,
                        }
                        print("Restore", data)
                        url = "/fw/redir/"
                        resp = self._http.post(url, data=data)
                        if not resp.success:
                            raise FbxException(f"Request failure: {resp}")
            return 0

        if self._conf.resp_save:
            print("get_port_forwardings(self): self._conf.resp_save")
            self._pfwds.save_to_db()

        if self._conf.resp_as_json and not self._conf.resp_archive:
            if self._conf.resp_as_yaml:
                print("ports:")
                datas = self._pfwds.json
                result = []
                for data in datas["result"]:
                    str_yaml = "- {"
                    for key_data in (
                        "comment",
                        "enabled",
                        "lan_port",
                        "wan_port_start",
                        "wan_port_end",
                        "lan_ip",
                        "src_ip",
                        "ip_proto",
                    ):
                        if key_data in (
                            "enabled",
                            "lan_port",
                            "wan_port_start",
                            "wan_port_end",
                        ):
                            str_yaml += f"'{key_data}': {data[key_data]},"
                        else:
                            str_yaml += f"'{key_data}': '{data[key_data]}',"
                    print(f"{str_yaml}" + "}")
                return {"result": result}
            return self._pfwds.json

        tcount = 0

        log(">>> get_enabled_port_forwarding")
        print("Enabled port forwardings")
        count = 0
        for pfwd in self._pfwds:
            if not pfwd.enabled:
                continue
            count += 1
            tcount += 1
            print(f"- {count}# {pfwd}")

        log(">>> get_disabled_port_forwarding")
        print("Disabled port forwardings")
        count = 0
        for pfwd in self._pfwds:
            if pfwd.enabled:
                continue
            count += 1
            tcount += 1
            print(f"- {count}# {pfwd}")

        return tcount > 0


class FbxServiceContact(FbxService):
    """Contact domain"""

    def init(self):
        pass

    def get_contacts(self):
        """List the contacts"""

        def load_from_archive(svc):
            contacts = FbxContacts(svc._ctrl, empty=True)
            t_contacts = FbxDbTable(
                "contact", "id", table_defs["contact"]["cols_def"]
            )
            contacts.load_from_db(svc._ctrl, FbxContact, t_contacts)
            return contacts

        if self._conf.resp_archive:
            self._contacts = load_from_archive(self)
        else:
            self._contacts = FbxContacts(self._ctrl)

        if len(self._contacts) == 0:
            if not self._conf.resp_restore:
                print("No contacts")
                return 0

        if self._conf.resp_restore:
            self._contacts = FbxContacts(self._ctrl)
            for contact in self._contacts:
                url = f"/contact/{contact.id}"
                self._http.delete(url, data={})

            self._contacts = load_from_archive(self)
            for contact in self._contacts:
                data = {
                    "display_name": contact.display_name,
                    "first_name": contact.first_name,
                    "last_name": contact.last_name,
                    "birthday": contact.birthday,
                    "notes": contact.notes,
                    "company": contact.company,
                    "photo_url": contact.photo_url,
                }
                url = "/contact/"
                resp = self._http.post(url, data=data)
                if not resp.success:
                    raise FbxException(f"Request failure: {resp}")
                client_id = resp.result["id"]

                if contact.numbers is not None:
                    for number in contact.numbers:
                        data = {
                            "contact_id": client_id,
                            "number": number.number,
                            "type": number.nbr_type,
                            "is_default": number.is_default,
                            "is_own": number.is_own,
                        }
                        resp = self._http.post("/number/", data=data)
                        print(resp.result)

                if contact.addresses is not None:
                    for address in contact.addresses:
                        data = {
                            "contact_id": client_id,
                            "street": address.street,
                            "type": address.address_type,
                            "city": address.city,
                            "zipcode": address.zipcode,
                            "number": address.number,
                            "country": address.country,
                            "street2": address.street2,
                        }
                        resp = self._http.post("/address/", data=data)
                        print(resp.result)

                if contact.emails is not None:
                    for email in contact.emails:
                        data = {
                            "contact_id": client_id,
                            "email": email.email,
                            "type": email.email_type,
                        }
                        resp = self._http.post("/email/", data=data)
                        print(resp.result)

                if contact.urls is not None:
                    for url_item in contact.urls:
                        data = {
                            "contact_id": client_id,
                            "url": url_item.url,
                            "type": url_item.url_type,
                        }
                        resp = self._http.post("/url/", data=data)
                        print(resp.result)
            return 0

        if not self._conf.resp_as_json:
            print(f"{len(self._contacts)} contacts")

        if self._conf.resp_save:
            self._contacts.save_to_db()

        if self._conf.resp_as_json and not self._conf.resp_archive:
            return self._contacts.json

        tcount = 0
        log(">>> get_contacts")
        print("Contacts")
        count = 0
        for contact in self._contacts:
            count += 1
            tcount += 1
            print(f"{count}# {contact}")

        return tcount > 0


class FbxServiceCall(FbxService):
    """Call domain"""

    def init(self):
        pass

    def get_new_calls_list(self):
        """List new calls"""
        log(">>> get_new_calls_list")
        return self._get_calls_list(True)

    def get_all_calls_list(self):
        """List all the calls"""
        log(">>> get_all_calls_list")
        return self._get_calls_list(False)

    def _get_calls_list(self, new_only):
        """List calls"""
        if self._conf.resp_archive:
            self._calls = FbxCalls(self._ctrl, empty=True)
            t_calls = FbxDbTable(
                "call_log", "id", table_defs["call_log"]["cols_def"]
            )
            self._calls.load_from_db(self._ctrl, FbxCall, t_calls)
        else:
            self._calls = FbxCalls(self._ctrl)

        if len(self._calls) == 0:
            print("No calls")
            return 0

        if not self._conf.resp_as_json:
            print(f"{len(self._calls)} calls")

        if self._conf.resp_save:
            self._calls.save_to_db()

        if self._conf.resp_as_json and not self._conf.resp_archive:
            return self._calls.json

        count = 0
        for call in self._calls:
            if new_only and not call.new:
                continue
            count += 1
            print(f"{count}# {call}")

        return count > 0

    def mark_calls_as_read(self):
        """Mark all the calls as read"""
        log(">>> mark_calls_as_read")
        uri = "/call/log/mark_all_as_read/"
        resp = self._http.post(uri, {})

        if not resp.success:
            raise FbxException(f"Request failure: {resp}")

        if self._conf.resp_as_json:
            return resp.whole_content

        return 0


class FbxServiceDownload(FbxService):
    """Download domain"""

    def get_downloads_list(self):
        """List downloads"""
        uri = "/downloads/"
        resp = self._http.get(uri)

        if not resp.success:
            raise FbxException(f"Request failure: {resp}")

        if self._conf.resp_as_json:
            return resp.whole_content

        count = 0
        dls = resp.result
        if dls:
            dl = {
                "Torrents": [x for x in dls if x.get("type") == "bt"],
                "HTTPs": [x for x in dls if x.get("type") == "http"],
                "FTPs": [x for x in dls if x.get("type") == "ftp"],
                "NewsGp": [x for x in dls if x.get("type") == "nzb"],
            }
            for dl_type in ["Torrents", "HTTPs", "FTPs", "NewsGp"]:
                nb = 0
                if dl[dl_type]:
                    for data in dl[dl_type]:
                        nb += 1
                        eta = str(timedelta(seconds=data.get("eta")))
                        rx_rate = data.get("rx_rate")
                        if rx_rate > 1000000:
                            rx_rate /= 1000000
                            rx_unit = "Mo/s"
                        elif rx_rate > 1000:
                            rx_rate /= 1000
                            rx_unit = "Ko/s"
                        else:
                            rx_unit = "o/s"
                        size = data.get("size")
                        completion = (
                            (data.get("rx_bytes") * 100 / size)
                            if size
                            else 0.0
                        )
                        print(f"{dl_type}:")
                        print(
                            f"  #{nb}: name: {data.get('name')} |"
                            f" tx_bytes: {data.get('tx_bytes')} |"
                            f" rx_bytes: {data.get('rx_bytes')}"
                            f" ({completion:.1f}%) |"
                            f" rx_rate: {rx_rate:.1f}{rx_unit} |"
                            f" ETA: {eta}"
                        )
                else:
                    print(f"{dl_type}:\t--")
                count += nb
        else:
            print("No download currently.")

        return count > 0


class FreeboxOSCtrl:
    """Main FreeboxOS controller"""

    def __init__(self):
        """Constructor"""
        self._conf = FbxConfiguration(g_app_desc)
        self._http = FbxHttp(self._conf)
        self._srv_auth = FbxServiceAuth(self._http, self._conf)
        self._srv_system = FbxServiceSystem(self._http, self._conf)
        self._srv_connection = FbxServiceConnection(self._http, self._conf)
        self._srv_storage = FbxServiceStorage(self._http, self._conf)
        self._srv_download = FbxServiceDownload(self._http, self._conf)
        self._srv_wifi = FbxServiceWifi(self._http, self._conf)
        self._srv_dhcp = FbxServiceDhcp(self._http, self._conf, self)
        self._srv_call = FbxServiceCall(self._http, self._conf, self)
        self._srv_contact = FbxServiceContact(self._http, self._conf, self)
        self._srv_pfw = FbxServicePortForwarding(self._http, self._conf, self)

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
    def srv_contact(self):
        return self._srv_contact

    @property
    def srv_port(self):
        return self._srv_pfw


class FreeboxOSCli:
    """ Command line (cli) interpreter and dispatch commands to controller """

    def __init__(self, controller):
        """ Constructor """
        self._ctrl = controller
        # Configure parser
        self._parser = argparse.ArgumentParser(
            description='Command line utility to control some FreeboxOS services.')
        # CLI related actions
        self._parser.add_argument(
            '--version',
            action='version',
            version="%(prog)s " + __version__)
        self._parser.add_argument(
            '-v',
            action='store_true',
            help='verbose mode')
        self._parser.add_argument(
            '--archive',
            action='store_true',
            help='read archive')
        self._parser.add_argument(
            '--save',
            action='store_true',
            help='store in archive')
        self._parser.add_argument(
            '--restore',
            action='store_true',
            help='restore from archive')
        self._parser.add_argument(
            '-j',
            action='store_true',
            help='simply print Freebox Server reponse in JSON format')
        self._parser.add_argument(
            '-y',
            action='store_true',
            help='simply print Freebox Server reponse in yaml format')
        self._parser.add_argument(
            '-c',
            nargs=1,
            dest='conf_path',
            default='.',
            help='path where to store/retrieve this app configuration files (default: local directory)')
        # Real freeboxOS actions
        group = self._parser.add_mutually_exclusive_group(required=True)
        group.add_argument(
            '--regapp',
            default=argparse.SUPPRESS,
            action='store_true',
            help='register this app to FreeboxOS and save result in configuration file' +
            ' (to be executed only once)')
        group.add_argument(
            '--wrstatus',
            default=argparse.SUPPRESS,
            action='store_true',
            help='get FreeboxOS current Wifi Radio status')
        group.add_argument(
            '--wron',
            default=argparse.SUPPRESS,
            action='store_true',
            help='turn FreeboxOS Wifi Radio ON')
        group.add_argument(
            '--wroff',
            default=argparse.SUPPRESS,
            action='store_true',
            help='turn FreeboxOS Wifi Radio OFF')
        group.add_argument(
            '--wpstatus',
            default=argparse.SUPPRESS,
            action='store_true',
            help='get FreeboxOS current Wifi Planning status')
        group.add_argument(
            '--wpon',
            default=argparse.SUPPRESS,
            action='store_true',
            help='turn FreeboxOS Wifi Planning ON')
        group.add_argument(
            '--wpoff',
            default=argparse.SUPPRESS,
            action='store_true',
            help='turn FreeboxOS Wifi Planning OFF')
        group.add_argument(
            '--dhcpleases',
            default=argparse.SUPPRESS,
            action='store_true',
            help='display the current DHCP leases info')
        group.add_argument(
            '--dhcpstleases',
            default=argparse.SUPPRESS,
            action='store_true',
            help='display the current DHCP static leases info')
        group.add_argument(
            '--pfwd',
            default=argparse.SUPPRESS,
            action='store_true',
            help='display the list of port forwardings info')

        group.add_argument(
            '--delete-all-pfwds',
            default=argparse.SUPPRESS,
            action='store_true',
            help='delete all port forwardings')
        group.add_argument(
            '--disable-all-pfwds',
            default=argparse.SUPPRESS,
            action='store_true',
            help='disable all port forwardings')
        group.add_argument(
            '--enable-all-pfwds',
            default=argparse.SUPPRESS,
            action='store_true',
            help='enable all port forwardings')
        group.add_argument(
            '--load-yaml',
            default=None,
            dest='load_yaml',
            nargs=1,      # Comma-separated list of Port-forwards
            help='Load port forwardind config from yaml file')
        """
        #### TODO:    START - Arguments to implement
        #self._parser.add_argument( '-c', nargs=1, dest='conf_path', default='.', help=...')
        group.add_argument(   # TODO: implement ...
            #'--delete-pfwds',
            '-D',
            # default=argparse.SUPPRESS,
            default='',   # Empty list as default
            #nargs=1,      # Comma-separated list of Port-forwards
            #dest='ports_list',
            action='store_true',
            help='delete specified port forwardings')
        group.add_argument(   # TODO: implement ...
            '--disable-pfwds',
            # default=argparse.SUPPRESS,
            default='',   # Empty list as default
            #nargs=1,      # Comma-separated list of Port-forwards
            #dest='ports_list',
            action='store_true',
            help='disable specified port forwardings')
        group.add_argument(   # TODO: implement ...
            '--enable-pfwds',
            # default=argparse.SUPPRESS,
            default='',   # Empty list as default
            #nargs=1,      # Comma-separated list of Port-forwards
            #dest='ports_list',
            action='store_true',
            help='enable specified port forwardings')
        group.add_argument(   # TODO: implement ...
            '--add-pfwds',
            # default=argparse.SUPPRESS,
            default='',   # Empty list as default
            #nargs=1,      # Comma-separated list of Port-forwards
            #dest='ports_list',
            action='store_true',
            help='add specific port forwardings')
        #### TODO:    END   - Arguments to implement
        """

        group.add_argument(
            '--clist',
            default=argparse.SUPPRESS,
            action='store_true',
            help='display the list of received calls')
        group.add_argument(
            '--contacts',
            default=argparse.SUPPRESS,
            action='store_true',
            help='display the list contacts')
        group.add_argument(
            '--cnew',
            default=argparse.SUPPRESS,
            action='store_true',
            help='display the list of new received calls')
        group.add_argument(
            '--cread',
            default=argparse.SUPPRESS,
            action='store_true',
            help='set read status for all received calls')
        group.add_argument(
            '--reboot',
            default=argparse.SUPPRESS,
            action='store_true',
            help='reboot the Freebox Server now!')
        group.add_argument(
            '--sinfo',
            default=argparse.SUPPRESS,
            action='store_true',
            help='display the system information')
        group.add_argument(
            '--einfo',
            default=argparse.SUPPRESS,
            action='store_true',
            help='display the line ethernet information')
        group.add_argument(
            '--linfo',
            default=argparse.SUPPRESS,
            action='store_true',
            help='display the line media (ADSL/Fiber) information')
        group.add_argument(
            '--dlist',
            default=argparse.SUPPRESS,
            action='store_true',
            help='display connected drives')
        group.add_argument(
            '--dspace',
            default=argparse.SUPPRESS,
            action='store_true',
            help='display spaces (total/used/free) on connected drives')
        group.add_argument(
            '--tlist',  # 't' stands for 'téléchargement'
            default=argparse.SUPPRESS,
            action='store_true',
            help='display downloads list')

        # Configure cmd=>callback association
        self._cmd_handlers = {
            'regapp': self._ctrl.srv_auth.register_app,
            'wrstatus': self._ctrl.srv_wifi.get_wifi_radio_state,
            'wron': self._ctrl.srv_wifi.set_wifi_radio_on,
            'wroff': self._ctrl.srv_wifi.set_wifi_radio_off,
            'wpstatus': self._ctrl.srv_wifi.get_wifi_planning,
            'wpon': self._ctrl.srv_wifi.set_wifi_planning_on,
            'wpoff': self._ctrl.srv_wifi.set_wifi_planning_off,
            'dhcpleases': self._ctrl.srv_dhcp.get_dhcp_leases,
            'dhcpstleases': self._ctrl.srv_dhcp.get_static_leases,

            'pfwd': self._ctrl.srv_port.get_port_forwardings,
            'add_pfwds': self._ctrl.srv_port.add_port_forwardings,

            'load_yaml': self._ctrl.srv_port.load_yaml,

            'delete_pfwds': self._ctrl.srv_port.delete_port_forwardings,
            'delete_all_pfwds': self._ctrl.srv_port.delete_all_port_forwardings,
            'disable_pfwds': self._ctrl.srv_port.disable_port_forwardings,
            'disable_all_pfwds': self._ctrl.srv_port.disable_all_port_forwardings,
            'enable_pfwds': self._ctrl.srv_port.enable_port_forwardings,
            'enable_all_pfwds': self._ctrl.srv_port.enable_all_port_forwardings,

            'clist': self._ctrl.srv_call.get_all_calls_list,
            'contacts': self._ctrl.srv_contact.get_contacts,
            'cnew': self._ctrl.srv_call.get_new_calls_list,
            'cread': self._ctrl.srv_call.mark_calls_as_read,
            'reboot': self._ctrl.srv_system.reboot,
            'sinfo': self._ctrl.srv_system.get_system_info,
            'einfo': self._ctrl.srv_connection.get_line_ethernet_info,
            'linfo': self._ctrl.srv_connection.get_line_media_info,
            'dlist': self._ctrl.srv_storage.get_connected_drives,
            'dspace': self._ctrl.srv_storage.get_storage_status,
            'tlist': self._ctrl.srv_download.get_downloads_list,
        }

    def parse_args(self, argv):
        """ Parse the parameters and execute the associated command """
        args = self._parser.parse_args(argv)
        argsdict = vars(args)

        # Activate verbose mode if requested
        if argsdict.get('v'):
            enable_log(True)
        del argsdict['v']

        # Activate json output if requested
        if argsdict.get('j'):
            self._ctrl.conf.resp_as_json = True
        del argsdict['j']

        # Activate yaml output if requested
        if argsdict.get('y'):
            self._ctrl.conf.resp_as_yaml = True
            self._ctrl.conf.resp_as_json = True
        del argsdict['y']

        # Activate read from archive
        if argsdict.get('archive'):
            self._ctrl.conf.resp_archive = True
        del argsdict['archive']

        # Activate write to archive
        if argsdict.get('save'):
            self._ctrl.conf.resp_save = True
        del argsdict['save']

        # Activate restore from archive
        if argsdict.get('restore'):
            self._ctrl.conf.resp_restore = True
        del argsdict['restore']

        # Set configuration path (local directory by default)
        conf_path = argsdict.get('conf_path')[0]
        if not os.path.isdir(conf_path):
            print('Configuration direcory does not exist: {}'.format(conf_path))
            sys.exit(1)
        self._ctrl.conf.conf_path = conf_path
        del argsdict['conf_path']

        yaml_path_list = argsdict.get('load_yaml')
        #if len(yaml_path_list) != 0:
        if yaml_path_list:
            yaml_path = yaml_path_list[0]
            if yaml_path != '':
                if not os.path.isfile(yaml_path):
                    print('yaml file does not exist: {}'.format(yaml_path))
                    sys.exit(1)
                #self._ctrl.conf.load_yaml = True
                print(f'yaml_path={yaml_path}')
                self._ctrl.conf.yaml_path = yaml_path

        return argsdict

    def dispatch(self, args):
        """ Call controller action """
        print(f'dispatch(self, {args}')
        for cmd in args:
            # retrieve callback associated to cmd and execute it, if not found
            # display help
            # Only invoke handler if args[cmd] != None: (avoid load_yaml None):
            if args[cmd]:
                print(f"Calling handler for cmd='{cmd}'")
                print(f"handler={ self._cmd_handlers.get(cmd) }")
                return self._cmd_handlers.get(cmd, self._parser.print_help)()


def main():
    ctrl = FreeboxOSCtrl()
    cli = FreeboxOSCli(ctrl)

    args = cli.parse_args(sys.argv[1:])

    want_regapp = True if 'regapp' in args else False
    ctrl.conf.load(want_regapp)

    rc = cli.dispatch(args)

    sys.exit(rc)


if __name__ == '__main__':
    main()
    """
    ctrl = FreeboxOSCtrl()
    cli = FreeboxOSCli(ctrl)

    args = cli.parse_args(sys.argv[1:])

    want_regapp = True if 'regapp' in args else False
    ctrl.conf.load(want_regapp)

    rc = cli.dispatch(args)

    sys.exit(rc)
    """

