# 1C OData — portable agent skill

[Русская инструкция](README.ru.md) · [Skill instructions](SKILL.md)

A configuration-independent skill for querying **1C:Enterprise through standard
OData**. It covers connection setup, published metadata, date filters, catalogs,
documents, registers, reliable extracts and troubleshooting. It contains no
organization-specific endpoints, accounts, data, or deployment rules.

## What is included

- English and Russian skill instructions and references.
- A small Python GET-only starter: one request/page, explicit execution, bounded
  responses, sanitized diagnostics and optional output (mode `0600` on POSIX).
- Offline tests. No dependency installation or live 1C access is needed to use
  the instructions; the helper needs Python 3.9+ and its standard library.

This is **not a connector subscription or a ready production ETL**. Reading a
skill gives an agent instructions; network access, credentials and an HTTP/tool
execution capability still have to be provided by the host.

## Install

Download the repository or the release archive. Keep the directory's name
`1c-odata` and its contents together.

- **Codex:** place the folder at `~/.agents/skills/1c-odata`, or in a project's
  `.agents/skills/1c-odata`. Invoke `$1c-odata`.
- **Claude Code:** use `~/.claude/skills/1c-odata` or
  `.claude/skills/1c-odata`.
- **Cursor / compatible Agent Skills hosts:** use the host's skill-import UI or
  supported skill directory, commonly `.cursor/skills/1c-odata` or
  `.agents/skills/1c-odata`. Check the documentation for your installed surface.
- **Grok or another bot:** if its host supports Agent Skills, import the same
  folder. Otherwise supply `SKILL.md` and the relevant references as instructions
  and configure a GET-only HTTP/function tool on your backend. A plain Grok chat,
  a GitHub review bot, or any other model does not acquire 1C network access by
  receiving an archive. The helper can serve as a backend example; you still
  need to implement the host's tool binding and authorization.
- **Other chats:** attach the English/Russian skill and relevant reference files.
  Supply approved data manually if that environment cannot make HTTP requests.

Local skill installation does not imply availability in a remote/cloud worker.
Install there separately if needed. Never distribute real credentials with the
skill.

## First use

Tell the agent:

> Use 1c-odata. Inspect our existing authorized connection and published metadata.
> Prepare a read-only query for last month's posted documents. Confirm the date
> meaning and timezone before executing; report completeness and freshness.

Provide your service root, private secret source, allowed objects and output
location. If publication is absent, follow
[connection setup](references/connection.md) with the administrator.
Useful details: [queries](references/queries.md), [loading](references/loading.md).

## Starter helper

```bash
python3 scripts/odata_get.py --resource Catalog_Items --select Ref_Key,Description --top 1
```

This prints a plan without connecting. `Catalog_Items` is an illustrative name,
not a promise that your configuration publishes it.

For an authorized real read, set `ODATA_BASE_URL`, `ODATA_USER` and
`ODATA_PASSWORD` in the private environment of the executing tool, then add
`--execute`. Use `--resource '$metadata'` for metadata. Raw persistence requires
`--output /your/approved/new-file.json`; the CLI otherwise returns aggregates.
On Windows, `0600` does not establish an ACL: verify directory/file access
permissions before using `--output`. Use `--allow-http` only for an explicitly trusted plaintext connection.

The starter accepts collection names, `$metadata`, and a single GUID key. It does not implement composite-key URLs or register functions; use an approved HTTP tool for those after checking metadata. A GUID entity read must include `Ref_Key` in `$select` so the response identity can be checked. Only the OData v3 JSON envelope is supported; Basic authentication is the bundled example, not a requirement for every publication.

Each invocation reads one page. It reports `complete=false` for collection
samples. Build and verify the required pagination/consistency contract before
using an extract as a production snapshot.

```bash
python3 -B -m unittest discover -s tests -v
```

Tests use synthetic data only. Native integration with each named agent and
each 1C publication must be validated in that environment. Automatic skill
selection accuracy is not certified by the presence of a folder.

## Sources

- [1C: publishing the standard interface](https://kb.1ci.com/1C_Enterprise_Platform/FAQ/Development/Integration/Publishing_standard_REST_API_for_your_infobase/?language=en)
- [1C: REST interface](https://1c-dn.com/1c_enterprise/rest_interface/)
- [OData v3 URL conventions](https://www.odata.org/documentation/odata-version-3-0/url-conventions/)
- [Codex skills](https://developers.openai.com/codex/skills/)
- [Cursor skill documentation](https://cursor.com/docs/context/skills)

Host documentation and supported paths may change; use the documentation for
the installed version. MIT licensed; this repository is not an official 1C SDK.
