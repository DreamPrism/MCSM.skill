# MCSManager API Endpoints

This file summarizes the endpoints used by the bundled CLI. The CLI sends API keys with the `x-request-api-key` header and also sends `X-Requested-With: XMLHttpRequest` plus `Content-Type: application/json; charset=utf-8`.

## Envelope

Most APIs return:

```json
{"status": 200, "data": {}, "time": 1710000000000}
```

Treat `status != 200` as an API error. For non-JSON responses, HTTP errors, and connection timeouts, return concise user-facing errors unless `--verbose` is active.

## Instance Status

| Code | Chinese |
| --- | --- |
| -1 | 忙碌 |
| 0 | 已停止 |
| 1 | 停止中 |
| 2 | 启动中 |
| 3 | 运行中 |

## Dashboard

| Operation | Method | Path |
| --- | --- | --- |
| Overview | GET | `/api/overview` |

## User

| Operation | Method | Path |
| --- | --- | --- |
| List users | GET | `/api/auth/search` |
| Create user | POST | `/api/auth` |
| Update user | PUT | `/api/auth` |
| Delete user | DELETE | `/api/auth` |

## Nodes

| Operation | Method | Path |
| --- | --- | --- |
| List nodes | GET | `/api/service/remote_services` |
| Add node | POST | `/api/service/remote_service` |
| Update node | PUT | `/api/service/remote_service` |
| Delete node | DELETE | `/api/service/remote_service` |
| Link node | POST | `/api/service/link_remote_service` |

## Instance

| Operation | Method | Path |
| --- | --- | --- |
| List instances | GET | `/api/service/remote_service_instances` |
| Instance detail | GET | `/api/instance` |
| Create instance | POST | `/api/instance` |
| Update instance | PUT | `/api/instance` |
| Delete instance | DELETE | `/api/instance` |
| Start | GET | `/api/protected_instance/open` |
| Stop | GET | `/api/protected_instance/stop` |
| Restart | GET | `/api/protected_instance/restart` |
| Kill | GET | `/api/protected_instance/kill` |
| Send command | GET | `/api/protected_instance/command` |
| Read log | GET | `/api/protected_instance/outputlog` |
| Reinstall | POST | `/api/protected_instance/install_instance` |

Common query keys are `uuid` for instance UUID and `remote_uuid` for node UUID.

## File Manager

| Operation | Method | Path |
| --- | --- | --- |
| List | GET | `/api/files/list` |
| Read | GET | `/api/files` |
| Write | PUT | `/api/files` |
| Download config | GET | `/api/files/download` |
| Upload config | GET | `/api/files/upload` |
| Copy | POST | `/api/files/copy` |
| Move | PUT | `/api/files/move` |
| Zip | POST | `/api/files/compress` |
| Unzip | POST | `/api/files/decompress` |
| Delete | DELETE | `/api/files` |
| Touch | POST | `/api/files/touch` |
| Mkdir | POST | `/api/files/mkdir` |

## Image Manager

| Operation | Method | Path |
| --- | --- | --- |
| List images | GET | `/api/environment/images` |
| Containers | GET | `/api/environment/containers` |
| Networks | GET | `/api/environment/networkModes` |
| Create image | POST | `/api/environment/image` |
| Create progress | GET | `/api/environment/progress` |

The public docs have also referenced `/api/environment/network` for networks. The CLI first calls `/api/environment/networkModes`; if that fails, it retries `/api/environment/network`.
