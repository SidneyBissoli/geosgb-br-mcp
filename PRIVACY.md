# Privacy Policy — geosgb-br-mcp

**Effective date:** 2026-12-17 · **Service:** `https://geosgb.sidneybissoli.com/mcp` (remote MCP server)

This service provides read-only access to public geological data of the
Geological Survey of Brazil (Serviço Geológico do Brasil, SGB/CPRM, GeoSGB):
mineral occurrences, geological outcrops and lithostratigraphic units. It
requires no account, no login, and no API key.

## What we collect

- **Nothing that identifies you.** The server does not log query content, the
  values of tool parameters, request bodies, or any user data.
- **Aggregate usage metrics:** event type (request, tool call, tool error,
  auth failure, rate-limited), tool or route name, and daily counts. These
  aggregates contain no IP addresses and no query content, and are publicly
  visible at `/metrics`.
- **Per-call telemetry:** for each call we record the tool name, the outcome
  (and error class), and the country and the network organisation of the
  request as reported by Cloudflare. No IP address and no query content are
  recorded.
- **MCP session id and client name:** on each `initialize` the server issues a
  random session id (UUID v4) and the client echoes it on later requests. It is
  kept only in the usage telemetry, to link the messages of one handshake; it is
  not stored anywhere else and identifies neither a person nor a device. The
  name of the client software declared in the handshake (`clientInfo.name`,
  normalised) is recorded on the handshake line only.
- **Request logs** (Cloudflare Workers Logs) carry only the HTTP method, path,
  response status, the names of the tools called and latency, never the
  request body, tool arguments or client IP.
- **Rate limiting** uses the client IP (`CF-Connecting-IP`) in ephemeral
  in-process memory only (token bucket). It is never persisted or logged by the
  application.

## Infrastructure

The service runs on Cloudflare Workers and Cloudflare Containers. Cloudflare,
as hosting provider, may process connection metadata (including IP addresses)
per its own [privacy policy](https://www.cloudflare.com/privacypolicy/).

## Upstream requests

Your queries are translated into requests to the public GeoSGB map services
(`geoportal.sgb.gov.br`, ArcGIS REST). Only the filters being looked up
(substance, state, area or point, record ids) are forwarded, never your
identity, IP address or any client metadata. The `search` tool and the
reference resources read data bundled with the server and contact no one.

## Data license

Data returned by this service comes from the Geological Survey of Brazil
(SGB/CPRM). The source publishes it openly but declares no license of use; each
response says so and carries the service's copyright text in its provenance
block (source URL, query, retrieval date, license). This service is not
endorsed by the Geological Survey of Brazil.

## Contact

Sidney da Silva Pereira Bissoli — sbissoli76@gmail.com
