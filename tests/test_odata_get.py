"""Offline contracts for the deliberately single-page OData reader."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from email.message import Message
from decimal import Decimal
from urllib.response import addinfourl
from urllib.parse import urlsplit
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1] / "scripts" / "odata_get.py"
spec = importlib.util.spec_from_file_location("odata_get", MODULE)
odata = importlib.util.module_from_spec(spec)
spec.loader.exec_module(odata)
BUILD_OPENER = odata.urllib.request.build_opener
ROUTES = {}
SOURCE_NUMBER = 0


class SyntheticHTTP(odata.urllib.request.HTTPHandler):
    """Exercise urllib Request/error/redirect processing without any socket."""
    def http_open(self, request):
        for base, (body, status, headers, calls) in ROUTES.items():
            if request.full_url == base or request.full_url.startswith(base + "/"):
                parsed = urlsplit(request.full_url)
                calls.append((request.get_method(), parsed.path + ("?" + parsed.query if parsed.query else ""),
                              dict(request.header_items()), request.data or b""))
                message = Message()
                for key, value in (headers or {}).items():
                    message[key] = value
                response = addinfourl(io.BytesIO(body), message, request.full_url, status)
                response.msg = "synthetic"
                return response
        raise AssertionError("No synthetic response registered")


@contextlib.contextmanager
def source(body=b'{"value": []}', status=200, headers=None):
    global SOURCE_NUMBER
    SOURCE_NUMBER += 1
    url = f"http://synthetic.invalid/source{SOURCE_NUMBER}/odata"
    calls = []
    ROUTES[url] = body, status, headers, calls
    try:
        with patch.object(odata.urllib.request, "build_opener", side_effect=lambda *handlers: BUILD_OPENER(SyntheticHTTP(), *handlers)):
            yield url, calls
    finally:
        del ROUTES[url]


class ReaderTests(unittest.TestCase):
    def client(self, url="https://example.invalid/odata", **kwargs):
        return odata.Client(url, "private-user", "private-password", **kwargs)

    def test_outgoing_get_and_header_auth(self):
        with source() as (url, calls):
            self.assertEqual(self.client(url, allow_http=True).get_json("Catalog_Test"), {"value": []})
        method, path, headers, body = calls[0]
        self.assertEqual((method, body), ("GET", b""))
        self.assertTrue(path.endswith("/odata/Catalog_Test?%24format=json"))
        self.assertTrue(headers["Authorization"].startswith("Basic "))
        self.assertNotIn("private", path)
        self.assertEqual(len(calls), 1)

    def test_encoding_unicode_space_and_literal_plus(self):
        url = self.client().build_url("Catalog_Тест", {"$filter": "Name eq 'a+b c'"})
        self.assertIn("a%2Bb%20c", url)
        self.assertNotIn("+", url)
        self.assertIn("Catalog_%D0%A2", url)

    def test_valid_resource_guid(self):
        self.client().build_url("Document_Test(guid'00000000-0000-4000-8000-000000000001')", {})

    def test_single_entity_get(self):
        key = "00000000-0000-4000-8000-000000000001"
        entity = {"Ref_Key": key, "Name": "private-name"}
        with source(json.dumps(entity).encode()) as (url, calls):
            self.assertEqual(self.client(url, allow_http=True).get_json(f"Document_Test(guid'{key}')"), entity)
        self.assertEqual(calls[0][0], "GET")
        self.assertIn(f"Document_Test(guid'{key}')", calls[0][1])
        self.assertEqual(calls[0][3], b"")

    def test_single_entity_requires_matching_key_and_no_error_envelope(self):
        key = "00000000-0000-4000-8000-000000000001"
        for entity in ({"Name": "no-key"}, {"Ref_Key": "00000000-0000-4000-8000-000000000002"},
                       {"Ref_Key": key, "error": {"message": "private-error"}},
                       {"Ref_Key": key, "d": {}}, {"Ref_Key": key, "@odata.context": "private-context"},
                       {"Ref_Key": key, "value": []}):
            with self.subTest(entity=entity), source(json.dumps(entity).encode()) as (url, _):
                with self.assertRaises(odata.ODataError):
                    self.client(url, allow_http=True).get_json(f"Document_Test(guid'{key}')")

    def test_cli_entity_only_aggregate(self):
        key = "00000000-0000-4000-8000-000000000001"
        with source(json.dumps({"Ref_Key": key, "Name": "private-name"}).encode()) as (url, _):
            output = io.StringIO()
            env = {"ODATA_BASE_URL": url, "ODATA_USER": "private-user", "ODATA_PASSWORD": "private-password"}
            with patch.dict(os.environ, env), contextlib.redirect_stdout(output):
                self.assertEqual(odata.main(["--execute", "--allow-http", "--resource", f"Document_Test(guid'{key}')"]), 0)
        self.assertEqual(json.loads(output.getvalue()), {"kind": "entity", "count": 1, "complete": False})

    def test_unsafe_bases_rejected(self):
        for url in ("ftp://host/odata", "https://u:p@host/odata", "https://host/?x=1",
                    "https://host/#x", "https://host/../x", "https://host/%2e%2e/x",
                    "https://host\\evil/x", "https://host/\n", "https:///odata"):
            with self.subTest(url=url), self.assertRaises(odata.ODataError):
                self.client(url)

    def test_http_requires_opt_in(self):
        with self.assertRaises(odata.ODataError):
            self.client("http://127.0.0.1/odata")

    def test_unsafe_resources_rejected(self):
        for resource in ("../x", "https://other/x", "Catalog_Test/Rows", "Test()", "Test?x=1",
                         "Test%2fRows", "Test(guid'not-a-uuid')", "Test\n", "1Test", "$batch"):
            with self.subTest(resource=resource), self.assertRaises(odata.ODataError):
                self.client().build_url(resource, {})

    def test_options_are_allowlisted_and_bounded(self):
        for options in ({"$format": "xml"}, {"method": "POST"}, {"$top": 1001}, {"$top": 0},
                        {"$skip": -1}, {"$inlinecount": "wrong"}, {"$filter": "x\r\ny"},
                        {"$top": True}, {"$top": "1.1"}, {"$select": ["Name"]}):
            with self.subTest(options=options), self.assertRaises(odata.ODataError):
                self.client().build_url("Catalog_Test", options)

    def test_no_redirect_following_and_no_retry(self):
        for status in (301, 302, 303, 307, 308):
            with self.subTest(status=status), source() as (target, target_calls):
                with source(status=status, headers={"Location": target}) as (url, calls):
                    with self.assertRaises(odata.ODataError) as error:
                        self.client(url, allow_http=True).get_json("Catalog_Test")
            self.assertEqual(str(error.exception), f"http_error status={status}")
            self.assertEqual((len(calls), len(target_calls)), (1, 0))

    def test_json_envelope_rejections(self):
        for body in (b"<html>private-password</html>", b"{", b"[]", b'{"d":{"results":[]}}',
                     b'{"value":{}}', b'{"value":[1]}', b'{"value":[],"odata.count":-1}',
                     b'{"value":[{}],"odata.count":"0"}', b'{"value":[],"odata.count":true}',
                     b'{"value":[],"odata.count":"1.5"}', b'{"value":[],"odata.count":null}',
                     b'{"value":[],"@odata.count":1}', b'{"value":[{"bad":NaN}]}'):
            with self.subTest(body=body), source(body) as (url, _):
                with self.assertRaises(odata.ODataError):
                    self.client(url, allow_http=True).get_json("Catalog_Test")

    def test_count_and_next_link_are_not_followed(self):
        value = {"value": [{}], "odata.count": "2", "odata.nextLink": "https://other.invalid/"}
        with source(json.dumps(value).encode()) as (url, calls):
            result = self.client(url, allow_http=True).get_json("Catalog_Test")
        self.assertEqual(result, value)
        self.assertEqual(len(calls), 1)

    def test_decimal_precision_is_preserved(self):
        with source(b'{"value":[{"Quantity":0.12345678901234567890123456789}]}') as (url, _):
            page = self.client(url, allow_http=True).get_json("Catalog_Test")
        self.assertEqual(page["value"][0]["Quantity"], Decimal("0.12345678901234567890123456789"))

    def test_response_limit(self):
        with source(b"x" * (5 * 1024 * 1024 + 1)) as (url, _):
            with self.assertRaisesRegex(odata.ODataError, "response_too_large"):
                self.client(url, allow_http=True).get_json("Catalog_Test")

    def test_timeout_and_tls_defaults(self):
        with patch.object(odata.urllib.request, "build_opener") as build:
            client = self.client(timeout=7)
            build.return_value.open.side_effect = TimeoutError("private-password private-user")
            with self.assertRaisesRegex(odata.ODataError, "network_error"):
                client.get_json("Catalog_Test")
            self.assertEqual(build.return_value.open.call_args.kwargs["timeout"], 7)
            # No custom insecure SSL context is installed.
            self.assertFalse(any(isinstance(x, odata.urllib.request.HTTPSHandler) for x in build.call_args.args))

    def test_metadata_and_html_rejection(self):
        xml = b'<edmx:Edmx xmlns:edmx="http://schemas.microsoft.com/ado/2007/06/edmx" Version="1.0"/>'
        with source(xml) as (url, calls):
            self.assertEqual(self.client(url, allow_http=True).get_metadata(), xml)
            self.assertTrue(calls[0][1].endswith("/odata/$metadata"))
        for body in (b"<html/>", b"<Edmx", b"<!DOCTYPE Edmx><Edmx/>", b"<Edmx/>",
                     ('<!DOCTYPE edmx:Edmx [<!ENTITY x "expanded">]><edmx:Edmx '
                      'xmlns:edmx="http://schemas.microsoft.com/ado/2007/06/edmx">&x;</edmx:Edmx>').encode("utf-16")):
            with self.subTest(body=body), source(body) as (url, _):
                with self.assertRaises(odata.ODataError):
                    self.client(url, allow_http=True).get_metadata()

    def test_plan_has_no_environment_or_network_requirement(self):
        output = io.StringIO()
        with patch.dict(os.environ, {}, clear=True), patch.object(odata.urllib.request, "build_opener") as build:
            with contextlib.redirect_stdout(output):
                self.assertEqual(odata.main([]), 0)
            build.assert_not_called()
        self.assertEqual(json.loads(output.getvalue())["mode"], "plan")

    def test_cli_page_only_aggregate_and_private_output(self):
        body = b'{"value":[{"private_field":"secret-content","Quantity":0.12345678901234567890123456789}],"odata.count":"2"}'
        with tempfile.TemporaryDirectory() as folder, source(body) as (url, _):
            path = Path(folder) / "page.json"
            env = {"ODATA_BASE_URL": url, "ODATA_USER": "private-user", "ODATA_PASSWORD": "private-password"}
            output = io.StringIO()
            with patch.dict(os.environ, env), contextlib.redirect_stdout(output):
                code = odata.main(["--execute", "--allow-http", "--resource", "Catalog_Test", "--output", str(path)])
            self.assertEqual(code, 0)
            summary = json.loads(output.getvalue())
            self.assertFalse(summary["complete"])
            self.assertEqual((summary["page_count"], summary["declared_count"]), (1, 2))
            self.assertNotIn("secret-content", output.getvalue())
            self.assertEqual(path.read_bytes(), body)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            with patch.dict(os.environ, env), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertNotEqual(odata.main(["--execute", "--allow-http", "--resource", "Catalog_Test", "--output", str(path)]), 0)
            self.assertEqual(path.read_bytes(), body)

    def test_errors_cannot_leak_server_body_url_or_credentials(self):
        with source(b"private-user private-password secret-body", status=500) as (url, _):
            env = {"ODATA_BASE_URL": url, "ODATA_USER": "private-user", "ODATA_PASSWORD": "private-password"}
            output, error = io.StringIO(), io.StringIO()
            with patch.dict(os.environ, env), contextlib.redirect_stdout(output), contextlib.redirect_stderr(error):
                self.assertEqual(odata.main(["--execute", "--allow-http", "--resource", "Catalog_Test"]), 1)
            self.assertEqual(error.getvalue().strip(), "http_error status=500")
            self.assertEqual(output.getvalue(), "")

    def test_cli_argument_errors_are_sanitized(self):
        for args in (["--password", "private-password"], ["--top", "private-password"]):
            error = io.StringIO()
            with contextlib.redirect_stderr(error):
                self.assertEqual(odata.main(args), 1)
            self.assertEqual(error.getvalue().strip(), "invalid_arguments")


if __name__ == "__main__":
    unittest.main()
