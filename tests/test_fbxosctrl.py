#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import os
from unittest.mock import MagicMock, patch

import pytest

from fbxosctrl import FreeboxOSCli, FreeboxOSCtrl
from fbxostools.fbxosbase import FbxConfiguration, FbxHttp, FbxResponse
from fbxostools.fbxosobj import (
    FbxDhcpDynamicLeases,
    FbxDhcpStaticLeases,
    FbxPortForwardings,
)


def test_api_address_major_version():
    """Verify major API version parsing for single and multi-digit versions."""
    conf = FbxConfiguration({"app_id": "test"})
    conf._addr_params = {
        "protocol": "https",
        "api_domain": "mafreebox.freebox.fr",
        "port": 443,
        "api_base_url": "/api/",
        "api_version": "16.1",
    }
    assert (
        conf.api_address("login")
        == "https://mafreebox.freebox.fr:443/api/v16/login"
    )

    conf._addr_params["api_version"] = "8.0"
    assert (
        conf.api_address("/dhcp/static_lease/")
        == "https://mafreebox.freebox.fr:443/api/v8/dhcp/static_lease/"
    )


def test_logout_url_not_duplicated(tmp_path):
    """Verify FbxHttp._logout() passes a relative URI to self.post()."""
    conf = FbxConfiguration({"app_id": "test"})
    conf.conf_path = str(tmp_path)
    http = FbxHttp(conf)
    http._is_logged_in = True
    http._session_token = "fake_token"

    fake_resp = FbxResponse(json.dumps({"success": True}))
    with patch.object(http, "post", return_value=fake_resp) as mock_post:
        http._logout()

    mock_post.assert_called_once_with("/login/logout/", no_login=True)
    assert http._is_logged_in is False
    assert http._session_token is None


def test_certificates_created_in_conf_path(tmp_path):
    """Verify certificate chain file is created inside conf_path."""
    conf = FbxConfiguration({"app_id": "test"})
    conf.conf_path = str(tmp_path)
    http = FbxHttp(conf)

    cert_path = http.certificates_file
    assert cert_path == os.path.join(
        str(tmp_path), "fbxosctrl_certificates.txt"
    )
    assert os.path.exists(cert_path)


def test_offline_empty_lists_make_no_http_calls():
    """Verify empty=True prevents any HTTP request on object lists."""
    ctrl = FreeboxOSCtrl()
    with patch.object(
        FbxHttp, "get", side_effect=AssertionError("Network call unexpected")
    ):
        dyn = FbxDhcpDynamicLeases(ctrl, empty=True)
        st = FbxDhcpStaticLeases(ctrl, empty=True)
        pfw = FbxPortForwardings(ctrl, empty=True)

    assert len(dyn) == 0
    assert len(st) == 0
    assert len(pfw) == 0


def test_to_csv_export():
    """Verify FbxObjList.to_csv() produces valid semicolon CSV output."""
    ctrl = FreeboxOSCtrl()
    ctrl.conf._addr_params = {
        "protocol": "https",
        "api_domain": "mafreebox.freebox.fr",
        "port": 443,
        "api_base_url": "/api/",
        "api_version": "16.1",
    }

    fake_leases = FbxResponse(
        json.dumps(
            {
                "success": True,
                "result": [
                    {
                        "mac": "AA:BB:CC:DD:EE:FF",
                        "hostname": "nas-test",
                        "ip": "192.168.0.32",
                        "lease_remaining": 3600,
                        "assign_time": 1700000000,
                        "refresh_time": 1700003600,
                        "is_static": True,
                        "comment": "NAS",
                    }
                ],
            }
        )
    )

    with patch.object(FbxHttp, "get", return_value=fake_leases):
        leases = FbxDhcpDynamicLeases(ctrl)

    csv_output = leases.to_csv()
    lines = csv_output.splitlines()
    assert len(lines) == 2
    assert lines[0].startswith("mac;hostname;ip;")
    assert "AA:BB:CC:DD:EE:FF;nas-test;192.168.0.32;3600" in lines[1]


def test_cli_csv_flag_parsing(tmp_path):
    """Verify --csv CLI flag sets resp_as_csv on configuration."""
    ctrl = FreeboxOSCtrl()
    cli = FreeboxOSCli(ctrl)
    args = cli.parse_args(["-c", str(tmp_path), "--dhcpleases", "--csv"])

    assert ctrl.conf.resp_as_csv is True
    assert args["dhcpleases"] is True


def test_fbx_response_validation():
    """Verify FbxResponse raises FbxException on malformed or error JSON."""
    with pytest.raises(Exception):
        FbxResponse(json.dumps({"result": {}}))

    err_payload = json.dumps(
        {"success": False, "msg": "Auth required", "error_code": "auth_required"}
    )
    resp = FbxResponse(err_payload)
    assert resp.success is False
    assert resp.error_code == "auth_required"


def test_disable_all_port_forwardings():
    """Verify disable_all_port_forwardings disables only active rules by ID."""
    ctrl = FreeboxOSCtrl()
    ctrl.conf.resp_archive = False
    ctrl.conf.resp_save = False

    pfwd_active = MagicMock(id=42, enabled=True)
    pfwd_inactive = MagicMock(id=99, enabled=False)

    with patch(
        "fbxosctrl.FbxPortForwardings",
        return_value=[pfwd_active, pfwd_inactive],
    ), patch.object(ctrl.srv_port, "disable_port") as mock_disable:
        rc = ctrl.srv_port.disable_all_port_forwardings()

    assert rc == 0
    mock_disable.assert_called_once_with(pfwd_active, 42)


def test_enable_all_port_forwardings():
    """Verify enable_all_port_forwardings enables only inactive rules by ID."""
    ctrl = FreeboxOSCtrl()
    ctrl.conf.resp_archive = False
    ctrl.conf.resp_save = False

    pfwd_active = MagicMock(id=42, enabled=True)
    pfwd_inactive = MagicMock(id=99, enabled=False)

    with patch(
        "fbxosctrl.FbxPortForwardings",
        return_value=[pfwd_active, pfwd_inactive],
    ), patch.object(ctrl.srv_port, "enable_port") as mock_enable:
        rc = ctrl.srv_port.enable_all_port_forwardings()

    assert rc == 0
    mock_enable.assert_called_once_with(pfwd_inactive, 99)


def test_delete_all_port_forwardings():
    """Verify delete_all_port_forwardings deletes every rule by its Freebox ID."""
    ctrl = FreeboxOSCtrl()
    ctrl.conf.resp_archive = False
    ctrl.conf.resp_save = False

    pfwd_1 = MagicMock(id=10)
    pfwd_2 = MagicMock(id=25)

    with patch(
        "fbxosctrl.FbxPortForwardings",
        return_value=[pfwd_1, pfwd_2],
    ), patch.object(ctrl.srv_port, "delete_port") as mock_delete:
        ctrl.srv_port.delete_all_port_forwardings()

    assert mock_delete.call_count == 2
    mock_delete.assert_any_call(pfwd_1, 10)
    mock_delete.assert_any_call(pfwd_2, 25)


def test_load_yaml_applies_defaults_and_posts_rules(tmp_path):
    """Verify load_yaml clears existing rules, fills defaults, and posts new ones."""
    yaml_file = tmp_path / "ports.yaml"
    yaml_file.write_text(
        "ports:\n"
        "  - comment: SSH\n"
        "    wan_port_start: 2222\n"
        "    lan_ip: 192.168.1.10\n",
        encoding="utf-8",
    )

    ctrl = FreeboxOSCtrl()
    ctrl.conf.yaml_path = str(yaml_file)

    fake_resp = FbxResponse(json.dumps({"success": True, "result": {"id": 1}}))

    with patch.object(
        ctrl.srv_port, "delete_all_port_forwardings"
    ) as mock_del_all, patch.object(
        ctrl.srv_port._http, "post", return_value=fake_resp
    ) as mock_post:
        rc = ctrl.srv_port.load_yaml()

    assert rc == 0
    mock_del_all.assert_called_once()
    mock_post.assert_called_once_with(
        "/fw/redir/",
        data={
            "enabled": True,
            "comment": "SSH",
            "lan_port": 22,
            "wan_port_end": 2222,
            "wan_port_start": 2222,
            "lan_ip": "192.168.1.10",
            "ip_proto": "tcp",
            "src_ip": "0.0.0.0",
        },
    )


def test_load_yaml_missing_ports_key_exits(tmp_path):
    """Verify load_yaml exits with code 1 when 'ports' key is missing."""
    yaml_file = tmp_path / "invalid.yaml"
    yaml_file.write_text("other_key:\n  - foo: bar\n", encoding="utf-8")

    ctrl = FreeboxOSCtrl()
    ctrl.conf.yaml_path = str(yaml_file)

    with patch.object(ctrl.srv_port, "delete_all_port_forwardings"), \
         pytest.raises(SystemExit) as exc_info:
        ctrl.srv_port.load_yaml()

    assert exc_info.value.code == 1


def test_load_yaml_invalid_file_does_not_delete_existing_rules(tmp_path):
    """Verify invalid YAML aborts before calling delete_all_port_forwardings."""
    yaml_file = tmp_path / "invalid.yaml"
    yaml_file.write_text("other_key:\n  - foo: bar\n", encoding="utf-8")

    ctrl = FreeboxOSCtrl()
    ctrl.conf.yaml_path = str(yaml_file)

    with patch.object(
        ctrl.srv_port, "delete_all_port_forwardings"
    ) as mock_del_all, pytest.raises(SystemExit) as exc_info:
        ctrl.srv_port.load_yaml()

    assert exc_info.value.code == 1
    mock_del_all.assert_not_called()


def test_load_yaml_missing_required_field_does_not_delete_rules(tmp_path):
    """Verify missing required field aborts before deleting existing rules."""
    yaml_file = tmp_path / "incomplete.yaml"
    yaml_file.write_text(
        "ports:\n"
        "  - comment: Incomplete rule without lan_ip\n"
        "    wan_port_start: 8080\n",
        encoding="utf-8",
    )

    ctrl = FreeboxOSCtrl()
    ctrl.conf.yaml_path = str(yaml_file)

    with patch.object(
        ctrl.srv_port, "delete_all_port_forwardings"
    ) as mock_del_all, pytest.raises(SystemExit) as exc_info:
        ctrl.srv_port.load_yaml()

    assert exc_info.value.code == 1
    mock_del_all.assert_not_called()


def test_pfwd_yaml_export(capsys):
    """Verify --pfwd --yaml exports rules in a format compatible with --load-yaml."""
    ctrl = FreeboxOSCtrl()
    ctrl.conf.resp_archive = False
    ctrl.conf.resp_save = False
    ctrl.conf.resp_as_yaml = True

    pfwd = MagicMock(
        comment="Web HTTPS",
        enabled=True,
        ip_proto="tcp",
        wan_port_start=443,
        wan_port_end=443,
        lan_ip="192.168.1.10",
        lan_port=443,
        src_ip="0.0.0.0",
    )

    with patch("fbxosctrl.FbxPortForwardings", return_value=[pfwd]):
        rc = ctrl.srv_port.get_port_forwardings()

    assert rc == 0
    captured = capsys.readouterr().out
    assert "ports:" in captured
    assert "comment: Web HTTPS" in captured
    assert "wan_port_start: 443" in captured
    assert "lan_ip: 192.168.1.10" in captured


def test_disable_specific_port_forwardings():
    """Verify --disable-pfwd disables only the specified rule IDs or comments."""
    ctrl = FreeboxOSCtrl()
    ctrl.conf.resp_save = False
    ctrl.conf.disable_pfwd_targets = ["3", "Web HTTPS"]

    pfwd_1 = MagicMock(id=3, comment="SSH")
    pfwd_2 = MagicMock(id=7, comment="Web HTTPS")

    with patch(
        "fbxosctrl.FbxPortForwardings",
        return_value=[pfwd_1, pfwd_2],
    ), patch.object(ctrl.srv_port, "disable_port") as mock_disable:
        rc = ctrl.srv_port.disable_port_forwardings()

    assert rc == 0
    assert mock_disable.call_count == 2
    mock_disable.assert_any_call(None, 3)
    mock_disable.assert_any_call(None, 7)


def test_enable_specific_port_forwardings():
    """Verify --enable-pfwd enables only the specified rule IDs or comments."""
    ctrl = FreeboxOSCtrl()
    ctrl.conf.resp_save = False
    ctrl.conf.enable_pfwd_targets = ["3"]

    pfwd_1 = MagicMock(id=3, comment="SSH")

    with patch(
        "fbxosctrl.FbxPortForwardings",
        return_value=[pfwd_1],
    ), patch.object(ctrl.srv_port, "enable_port") as mock_enable:
        rc = ctrl.srv_port.enable_port_forwardings()

    assert rc == 0
    mock_enable.assert_called_once_with(None, 3)


def test_delete_specific_port_forwardings():
    """Verify --delete-pfwd deletes matching rules by ID or comment."""
    ctrl = FreeboxOSCtrl()
    ctrl.conf.resp_save = False
    ctrl.conf.delete_pfwd_targets = ["3", "Old Rule"]

    pfwd_1 = MagicMock(id=3, comment="SSH")
    pfwd_2 = MagicMock(id=9, comment="Old Rule")

    with patch(
        "fbxosctrl.FbxPortForwardings",
        return_value=[pfwd_1, pfwd_2],
    ), patch.object(ctrl.srv_port, "delete_port") as mock_delete:
        rc = ctrl.srv_port.delete_port_forwardings()

    assert rc == 0
    assert mock_delete.call_count == 2
    mock_delete.assert_any_call(None, 3)
    mock_delete.assert_any_call(None, 9)


def test_delete_specific_port_forwardings_unknown_target_exits():
    """Verify --delete-pfwd exits with code 1 when ID or comment does not exist."""
    ctrl = FreeboxOSCtrl()
    ctrl.conf.resp_save = False
    ctrl.conf.delete_pfwd_targets = ["NonExistentRule"]

    pfwd = MagicMock(id=1, comment="SSH")

    with patch(
        "fbxosctrl.FbxPortForwardings",
        return_value=[pfwd],
    ), patch.object(
        ctrl.srv_port, "delete_port"
    ) as mock_delete, pytest.raises(SystemExit) as exc_info:
        ctrl.srv_port.delete_port_forwardings()

    assert exc_info.value.code == 1
    mock_delete.assert_not_called()
