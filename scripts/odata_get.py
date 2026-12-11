#!/usr/bin/env python3
"""One bounded GET; GUID entity reads must select Ref_Key. Never a completeness proof."""
import argparse
import base64
import json
import math
import os
from decimal import Decimal
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET

MAX_BYTES = 5 * 1024 * 1024
OPTIONS = {"$select", "$filter", "$expand", "$orderby", "$top", "$skip", "$inlinecount"}
EDMX = {"http://schemas.microsoft.com/ado/2007/06/edmx",
        "http://schemas.microsoft.com/ado/2008/10/edmx", "http://schemas.microsoft.com/ado/2009/11/edmx"}


class ODataError(Exception):
    """Safe code and optional HTTP status, without source details."""


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        raise ODataError("invalid_arguments")


class NoDTD(ET.TreeBuilder):
    def doctype(self, *args):
        raise ValueError()


def reject_constant(value):
    raise ValueError()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ODataError(f"http_error status={code}")


def resource_name(value):
    if not isinstance(value, str):
        raise ODataError("invalid_resource")
    if value == "$metadata":
        return value
    match = re.fullmatch(r"(.+)\(guid'([0-9a-fA-F-]{36})'\)", value)
    name = match[1] if match else value
    if match:
        try:
            if str(uuid.UUID(match[2])) != match[2].lower():
                raise ValueError()
        except ValueError:
            raise ODataError("invalid_resource") from None
    if not name or not all(c == "_" or unicodedata.category(c).startswith("L") or
                           (i > 0 and unicodedata.category(c) == "Nd") for i, c in enumerate(name)):
        raise ODataError("invalid_resource")
    return value


def query_options(options):
    if options is None:
        options = {}
    if not isinstance(options, dict) or set(options) - OPTIONS:
        raise ODataError("invalid_option")
    result = dict(options)
    for key, value in result.items():
        if isinstance(value, bool) or not isinstance(value, (str, int)) or any(ord(c) < 32 or ord(c) == 127 for c in str(value)):
            raise ODataError("invalid_option")
        if key in {"$top", "$skip"}:
            if not re.fullmatch(r"[0-9]+", str(value)) or not (1 <= int(value) <= 1000 if key == "$top" else int(value) >= 0):
                raise ODataError("invalid_option")
        elif not isinstance(value, str) or not value:
            raise ODataError("invalid_option")
        if key == "$inlinecount" and value not in {"none", "allpages"}:
            raise ODataError("invalid_option")
    result["$format"] = "json"
    return result


class Client:
    def __init__(self, base_url, user, password, allow_http=False, timeout=30):
        try:
            if not isinstance(base_url, str) or any(c.isspace() or ord(c) < 32 for c in base_url) or "\\" in base_url:
                raise ValueError()
            parts = urllib.parse.urlsplit(base_url)
            path = urllib.parse.unquote(parts.path)
            if (parts.scheme not in {"https", "http"} or not parts.hostname or parts.username is not None or
                    parts.password is not None or parts.query or parts.fragment or "?" in base_url or "#" in base_url or
                    any(c in path for c in "\\?#") or any(p in {".", ".."} for p in path.split("/")) or
                    any(c.isspace() or c in "%\\" for c in parts.hostname) or
                    (parts.port is not None and not 1 <= parts.port <= 65535)):
                raise ValueError()
        except (ValueError, TypeError):
            raise ODataError("invalid_base_url") from None
        if parts.scheme == "http" and not allow_http:
            raise ODataError("http_requires_opt_in")
        if isinstance(timeout, bool) or not isinstance(timeout, (float, int)) or not math.isfinite(timeout) or not 0 < timeout <= 300:
            raise ODataError("invalid_timeout")
        if not isinstance(user, str) or not isinstance(password, str) or not user or not password or ":" in user:
            raise ODataError("invalid_credentials")
        self.base_url, self.timeout = base_url.rstrip("/"), timeout
        self._authorization = "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode("ascii")
        # urllib's HTTPSHandler defaults to system certificate and hostname verification.
        self._opener = urllib.request.build_opener(NoRedirect())
        self._last_body = b""

    def build_url(self, resource, options=None):
        name = resource_name(resource)
        if name == "$metadata":
            if options:
                raise ODataError("invalid_option")
            return self.base_url + "/$metadata"
        query = urllib.parse.urlencode(query_options(options), quote_via=urllib.parse.quote, safe="")
        return self.base_url + "/" + urllib.parse.quote(name, safe="()'") + "?" + query

    def _get(self, resource, options=None):
        request = urllib.request.Request(self.build_url(resource, options), data=None, method="GET",
                                         headers={"Authorization": self._authorization, "Accept": "application/xml" if resource == "$metadata" else "application/json"})
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                if response.status != 200:
                    raise ODataError(f"http_error status={response.status}")
                body = response.read(MAX_BYTES + 1)
        except urllib.error.HTTPError as error:
            status = error.code
            error.close()
            raise ODataError(f"http_error status={status}") from None
        except ODataError:
            raise
        except Exception:
            raise ODataError("network_error") from None
        if len(body) > MAX_BYTES:
            raise ODataError("response_too_large")
        self._last_body = body
        return body

    def get_json(self, resource, options=None):
        if resource == "$metadata":
            raise ODataError("invalid_resource")
        try:
            value = json.loads(self._get(resource, options), parse_float=Decimal, parse_constant=reject_constant)
        except (ValueError, UnicodeError):
            raise ODataError("invalid_json") from None
        if (not isinstance(value, dict) or "error" in value or "d" in value or
                any(key.startswith("@odata.") for key in value)):
            raise ODataError("invalid_envelope")
        entity = re.fullmatch(r".+\(guid'([0-9a-fA-F-]{36})'\)", resource)
        if entity:
            if (any(key in value for key in ("value", "odata.count", "odata.nextLink")) or
                    not isinstance(value.get("Ref_Key"), str) or value["Ref_Key"].lower() != entity[1].lower()):
                raise ODataError("invalid_entity")
            return value
        if not isinstance(value.get("value"), list) or not all(isinstance(row, dict) for row in value["value"]):
            raise ODataError("invalid_envelope")
        if "odata.count" in value:
            count = value["odata.count"]
            if isinstance(count, bool) or not isinstance(count, (int, str)) or not re.fullmatch(r"[0-9]+", str(count)) or int(count) < len(value["value"]):
                raise ODataError("invalid_count")
        return value

    def get_metadata(self):
        body = self._get("$metadata")
        try:
            if b"<!DOCTYPE" in body.upper() or b"<!ENTITY" in body.upper():
                raise ValueError()
            root = ET.fromstring(body, parser=ET.XMLParser(target=NoDTD()))
            if root.tag not in {"{" + namespace + "}Edmx" for namespace in EDMX}:
                raise ValueError()
        except (ET.ParseError, ValueError):
            raise ODataError("invalid_metadata") from None
        return body


def main(argv=None):
    parser = SafeParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--resource", default="$metadata")
    for name in ("filter", "select", "orderby", "inlinecount"):
        parser.add_argument("--" + name)
    parser.add_argument("--top", type=int, default=1)
    parser.add_argument("--skip", type=int)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--allow-http", action="store_true")
    parser.add_argument("--output")
    try:
        args = parser.parse_args(argv)
        resource_name(args.resource)
        options = {"$" + key: getattr(args, key) for key in ("filter", "select", "orderby", "top", "skip", "inlinecount") if getattr(args, key) is not None}
        query_options(options)
        if args.resource == "$metadata" and any(getattr(args, key) is not None for key in ("filter", "select", "orderby", "skip", "inlinecount")):
            raise ODataError("invalid_option")
        if not args.execute:
            print(json.dumps({"mode": "plan", "method": "GET", "resource": args.resource, "complete": False}))
            return 0
        client = Client(os.environ.get("ODATA_BASE_URL"), os.environ.get("ODATA_USER"), os.environ.get("ODATA_PASSWORD"), allow_http=args.allow_http)
        if args.resource == "$metadata":
            summary = {"kind": "metadata", "bytes": len(client.get_metadata()), "complete": False}
        else:
            page = client.get_json(args.resource, options)
            if "value" not in page:
                summary = {"kind": "entity", "count": 1, "complete": False}
            else:
                summary = {"kind": "page", "page_count": len(page["value"]), "declared_count": int(page["odata.count"]) if "odata.count" in page else None,
                           "has_next": bool(page.get("odata.nextLink")), "complete": False}
        if args.output:
            try:
                descriptor = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(descriptor, "wb") as target:
                    target.write(client._last_body)
            except OSError:
                raise ODataError("output_error") from None
        print(json.dumps(summary))
        return 0
    except ODataError as error:
        print(str(error), file=sys.stderr)
        return 1
    except Exception:
        print("internal_error", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
