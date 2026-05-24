from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Annotated, Any

import typer

from .client import McsmClient
from .config import add_panel, get_panel, iter_panels, load_config, public_panel_rows, remove_panel, select_panel
from .errors import ApiError, ConfigError, McsmError
from .render import ok, print_json, status_name, summarize_instance, summarize_node, table

TYPER_KWARGS = {
    "rich_markup_mode": None,
    "pretty_exceptions_enable": False,
}

app = typer.Typer(
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
    **TYPER_KWARGS,
)
panel_app = typer.Typer(no_args_is_help=True, **TYPER_KWARGS)
node_app = typer.Typer(no_args_is_help=True, **TYPER_KWARGS)
instance_app = typer.Typer(no_args_is_help=True, **TYPER_KWARGS)
user_app = typer.Typer(no_args_is_help=True, **TYPER_KWARGS)
file_app = typer.Typer(no_args_is_help=True, **TYPER_KWARGS)
image_app = typer.Typer(no_args_is_help=True, **TYPER_KWARGS)
raw_app = typer.Typer(no_args_is_help=True, **TYPER_KWARGS)
report_app = typer.Typer(no_args_is_help=True, **TYPER_KWARGS)
batch_app = typer.Typer(no_args_is_help=True, **TYPER_KWARGS)

app.add_typer(panel_app, name="panel")
app.add_typer(node_app, name="node")
app.add_typer(instance_app, name="instance")
app.add_typer(user_app, name="user")
app.add_typer(file_app, name="file")
app.add_typer(image_app, name="image")
app.add_typer(raw_app, name="raw")
app.add_typer(report_app, name="report")
instance_app.add_typer(batch_app, name="batch")


PanelOpt = Annotated[str | None, typer.Option("--panel", help="Configured panel alias")]
JsonOpt = Annotated[bool, typer.Option("--json", help="Print stable JSON")]
VerboseOpt = Annotated[bool, typer.Option("--verbose", help="Show diagnostic details")]
YesOpt = Annotated[bool, typer.Option("--yes", "-y", help="Confirm dangerous operation")]


def main() -> None:
    app()


@app.callback()
def _root() -> None:
    """MCSManager panel helper."""


def _client(panel_alias: str | None) -> McsmClient:
    return McsmClient(get_panel(panel_alias))


def _handle_error(exc: Exception, verbose: bool = False) -> None:
    if isinstance(exc, ApiError) and verbose:
        detail = f"{exc} (method={exc.method}, path={exc.path}, api_status={exc.status}, http={exc.http_status})"
    else:
        detail = str(exc)
    typer.echo(f"错误: {detail}", err=True)
    raise typer.Exit(1)


def _parse_pairs(items: list[str] | None) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for item in items or []:
        if "=" not in item:
            raise ConfigError(f"参数需要 k=v 格式: {item}")
        key, value = item.split("=", 1)
        parsed[key] = value
    return parsed


def _parse_body(value: str | None) -> Any:
    if not value:
        return None
    if value.startswith("@"):
        value = Path(value[1:]).read_text(encoding="utf-8")
    return json.loads(value)


def _confirm(action: str, summary: str, yes: bool) -> None:
    if yes:
        return
    if not sys.stdin.isatty():
        raise ConfigError(f"{action} 需要确认。受影响对象: {summary}。确认后请添加 --yes。")
    if not typer.confirm(f"{action}: {summary}。确认执行？"):
        raise typer.Abort()


def _show(data: Any, as_json: bool, title: str = "结果") -> None:
    if as_json:
        print_json(data)
    elif isinstance(data, list):
        rows = [_flat_row(item) for item in data]
        cols = sorted({k for row in rows for k in row})[:8] or ["结果"]
        table(title, cols, rows)
    elif isinstance(data, dict):
        rows = [{"字段": k, "值": v} for k, v in _flat_row(data).items()]
        table(title, ["字段", "值"], rows)
    else:
        ok(str(data))


def _flat_row(item: Any) -> dict[str, Any]:
    if not isinstance(item, dict):
        return {"结果": item}
    row: dict[str, Any] = {}
    for key, value in item.items():
        if key.lower() in {"apikey", "api_key", "password", "passkey"}:
            continue
        if isinstance(value, (str, int, float, bool)) or value is None:
            row[str(key)] = value
    return row


def _remote_query(node: str | None = None, instance: str | None = None, **extra: Any) -> dict[str, Any]:
    query = {"remote_uuid": node, "uuid": instance}
    query.update(extra)
    return query


@panel_app.command("add")
def panel_add(
    alias: Annotated[str, typer.Option("--alias")],
    url: Annotated[str, typer.Option("--url")],
    api_key: Annotated[str, typer.Option("--api-key", prompt=False, hide_input=True)],
    default: Annotated[bool, typer.Option("--default")] = False,
) -> None:
    try:
        add_panel(alias, url, api_key, default)
        ok(f"面板 {alias} 已保存")
    except McsmError as exc:
        _handle_error(exc)


@panel_app.command("list")
def panel_list(as_json: JsonOpt = False) -> None:
    try:
        rows = public_panel_rows(load_config())
        if as_json:
            print_json(rows)
        else:
            table("已配置面板", ["alias", "url", "default"], rows)
    except McsmError as exc:
        _handle_error(exc)


@panel_app.command("use")
def panel_use(alias: str) -> None:
    try:
        select_panel(alias)
        ok(f"默认面板已切换为 {alias}")
    except McsmError as exc:
        _handle_error(exc)


@panel_app.command("remove")
def panel_remove(alias: str, yes: YesOpt = False) -> None:
    try:
        _confirm("移除面板配置", f"面板 {alias}", yes)
        remove_panel(alias)
        ok(f"面板 {alias} 已移除")
    except McsmError as exc:
        _handle_error(exc)


@panel_app.command("test")
def panel_test(panel: PanelOpt = None, verbose: VerboseOpt = False, as_json: JsonOpt = False) -> None:
    try:
        ref = get_panel(panel)
        with McsmClient(ref) as client:
            data = client.get("/api/overview")
        _show({"panel": ref.alias, "ok": True, "overview": data}, as_json, "面板测试")
    except Exception as exc:
        _handle_error(exc, verbose)


@app.command("overview")
def overview(panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    try:
        with _client(panel) as client:
            _show(client.get("/api/overview"), as_json, "概览")
    except Exception as exc:
        _handle_error(exc, verbose)


@node_app.command("list")
def node_list(panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    try:
        with _client(panel) as client:
            data = client.get("/api/service/remote_services")
        rows = _as_list(data)
        if as_json:
            print_json(rows)
        else:
            table("节点列表", ["名称", "UUID", "在线", "版本", "实例", "运行", "CPU", "内存"], [summarize_node(x) for x in rows])
    except Exception as exc:
        _handle_error(exc, verbose)


@node_app.command("add")
def node_add(body: Annotated[str, typer.Option("--body", help="JSON or @file")], panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("POST", "/api/service/remote_service", panel, None, body, as_json, verbose, "节点已添加")


@node_app.command("update")
def node_update(body: Annotated[str, typer.Option("--body", help="JSON or @file")], panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("PUT", "/api/service/remote_service", panel, None, body, as_json, verbose, "节点已更新")


@node_app.command("delete")
def node_delete(node: Annotated[str, typer.Option("--node")], panel: PanelOpt = None, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    try:
        ref = get_panel(panel)
        _confirm("删除节点", f"面板 {ref.alias}, 节点 {node}", yes)
        with McsmClient(ref) as client:
            client.delete("/api/service/remote_service", query={"uuid": node})
        ok("节点已删除")
    except Exception as exc:
        _handle_error(exc, verbose)


@node_app.command("link")
def node_link(body: Annotated[str, typer.Option("--body", help="JSON or @file")], panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("POST", "/api/service/link_remote_service", panel, None, body, as_json, verbose, "节点连接请求已发送")


@instance_app.command("list")
def instance_list(node: Annotated[str | None, typer.Option("--node")] = None, panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    try:
        with _client(panel) as client:
            data = client.get("/api/service/remote_service_instances", query={"remote_uuid": node})
        rows = _as_list(data)
        if as_json:
            print_json(rows)
        else:
            table("实例列表", ["名称", "UUID", "状态", "在线", "版本", "CPU", "内存"], [summarize_instance(x) for x in rows])
    except Exception as exc:
        _handle_error(exc, verbose)


@instance_app.command("detail")
def instance_detail(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("GET", "/api/instance", panel, _remote_query(node, instance), None, as_json, verbose, "实例详情")


@instance_app.command("create")
def instance_create(body: Annotated[str, typer.Option("--body", help="JSON or @file")], panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("POST", "/api/instance", panel, None, body, as_json, verbose, "实例已创建")


@instance_app.command("update")
def instance_update(body: Annotated[str, typer.Option("--body", help="JSON or @file")], panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("PUT", "/api/instance", panel, None, body, as_json, verbose, "实例已更新")


@instance_app.command("delete")
def instance_delete(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], panel: PanelOpt = None, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _danger_instance("删除实例", "DELETE", "/api/instance", node, instance, panel, yes, verbose)


@instance_app.command("start")
def instance_start(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], panel: PanelOpt = None, verbose: VerboseOpt = False) -> None:
    _action_instance("启动实例", "GET", "/api/protected_instance/open", node, instance, panel, verbose)


@instance_app.command("stop")
def instance_stop(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], panel: PanelOpt = None, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _danger_instance("停止实例", "GET", "/api/protected_instance/stop", node, instance, panel, yes, verbose)


@instance_app.command("restart")
def instance_restart(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], panel: PanelOpt = None, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _danger_instance("重启实例", "GET", "/api/protected_instance/restart", node, instance, panel, yes, verbose)


@instance_app.command("kill")
def instance_kill(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], panel: PanelOpt = None, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _danger_instance("强制结束实例", "GET", "/api/protected_instance/kill", node, instance, panel, yes, verbose)


@instance_app.command("command")
def instance_command(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], command: Annotated[str, typer.Option("--command")], panel: PanelOpt = None, verbose: VerboseOpt = False) -> None:
    _action_instance("命令已发送", "GET", "/api/protected_instance/command", node, instance, panel, verbose, command=command)


@instance_app.command("log")
def instance_log(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("GET", "/api/protected_instance/outputlog", panel, _remote_query(node, instance), None, as_json, verbose, "实例日志")


@instance_app.command("reinstall")
def instance_reinstall(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], body: Annotated[str | None, typer.Option("--body", help="JSON or @file")] = None, panel: PanelOpt = None, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _danger_instance("重装实例", "POST", "/api/protected_instance/install_instance", node, instance, panel, yes, verbose, body=body)


@user_app.command("list")
def user_list(panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("GET", "/api/auth/search", panel, None, None, as_json, verbose, "用户列表")


@user_app.command("create")
def user_create(body: Annotated[str, typer.Option("--body", help="JSON or @file")], panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("POST", "/api/auth", panel, None, body, as_json, verbose, "用户已创建")


@user_app.command("update")
def user_update(body: Annotated[str, typer.Option("--body", help="JSON or @file")], panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("PUT", "/api/auth", panel, None, body, as_json, verbose, "用户已更新")


@user_app.command("delete")
def user_delete(username: Annotated[str, typer.Option("--username")], panel: PanelOpt = None, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    try:
        ref = get_panel(panel)
        _confirm("删除用户", f"面板 {ref.alias}, 用户 {username}", yes)
        with McsmClient(ref) as client:
            client.delete("/api/auth", query={"username": username})
        ok("用户已删除")
    except Exception as exc:
        _handle_error(exc, verbose)


@file_app.command("list")
def file_list(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], path: Annotated[str, typer.Option("--path")] = "/", panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("GET", "/api/files/list", panel, _remote_query(node, instance, target=path), None, as_json, verbose, "文件列表")


@file_app.command("read")
def file_read(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], path: Annotated[str, typer.Option("--path")], panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("GET", "/api/files", panel, _remote_query(node, instance, target=path), None, as_json, verbose, "文件内容")


@file_app.command("write")
def file_write(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], path: Annotated[str, typer.Option("--path")], body: Annotated[str, typer.Option("--body", help="JSON/string or @file")], panel: PanelOpt = None, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    try:
        ref = get_panel(panel)
        _confirm("写入文件", f"面板 {ref.alias}, 节点 {node}, 实例 {instance}, 路径 {path}", yes)
        payload = _parse_body_lenient(body)
        with McsmClient(ref) as client:
            client.put("/api/files", query=_remote_query(node, instance, target=path), body=payload)
        ok("文件已写入")
    except Exception as exc:
        _handle_error(exc, verbose)


@file_app.command("download")
def file_download(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], path: Annotated[str, typer.Option("--path")], panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("GET", "/api/files/download", panel, _remote_query(node, instance, target=path), None, as_json, verbose, "下载配置")


@file_app.command("upload")
def file_upload(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], path: Annotated[str, typer.Option("--path")], panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("GET", "/api/files/upload", panel, _remote_query(node, instance, target=path), None, as_json, verbose, "上传配置")


def _file_mutation(name: str, method: str, endpoint: str, node: str, instance: str, path: str, dest: str | None, panel: str | None, yes: bool, verbose: bool) -> None:
    try:
        ref = get_panel(panel)
        summary = f"面板 {ref.alias}, 节点 {node}, 实例 {instance}, 路径 {path}"
        if dest:
            summary += f" -> {dest}"
        _confirm(name, summary, yes)
        body = {"target": path, "source": path, "destination": dest, "dest": dest}
        with McsmClient(ref) as client:
            client.request(method, endpoint, query=_remote_query(node, instance, target=path), body=body)
        ok(f"{name} 已完成")
    except Exception as exc:
        _handle_error(exc, verbose)


@file_app.command("copy")
def file_copy(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], path: Annotated[str, typer.Option("--path")], dest: Annotated[str, typer.Option("--dest")], panel: PanelOpt = None, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _file_mutation("复制文件", "POST", "/api/files/copy", node, instance, path, dest, panel, yes, verbose)


@file_app.command("move")
def file_move(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], path: Annotated[str, typer.Option("--path")], dest: Annotated[str, typer.Option("--dest")], panel: PanelOpt = None, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _file_mutation("移动文件", "PUT", "/api/files/move", node, instance, path, dest, panel, yes, verbose)


@file_app.command("zip")
def file_zip(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], path: Annotated[str, typer.Option("--path")], dest: Annotated[str | None, typer.Option("--dest")] = None, panel: PanelOpt = None, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _file_mutation("压缩文件", "POST", "/api/files/compress", node, instance, path, dest, panel, yes, verbose)


@file_app.command("unzip")
def file_unzip(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], path: Annotated[str, typer.Option("--path")], dest: Annotated[str | None, typer.Option("--dest")] = None, panel: PanelOpt = None, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _file_mutation("解压文件", "POST", "/api/files/decompress", node, instance, path, dest, panel, yes, verbose)


@file_app.command("delete")
def file_delete(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], path: Annotated[str, typer.Option("--path")], panel: PanelOpt = None, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _file_mutation("删除文件", "DELETE", "/api/files", node, instance, path, None, panel, yes, verbose)


@file_app.command("touch")
def file_touch(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], path: Annotated[str, typer.Option("--path")], panel: PanelOpt = None, verbose: VerboseOpt = False) -> None:
    _generic("POST", "/api/files/touch", panel, _remote_query(node, instance, target=path), {"target": path}, False, verbose, "文件已创建")


@file_app.command("mkdir")
def file_mkdir(node: Annotated[str, typer.Option("--node")], instance: Annotated[str, typer.Option("--instance")], path: Annotated[str, typer.Option("--path")], panel: PanelOpt = None, verbose: VerboseOpt = False) -> None:
    _generic("POST", "/api/files/mkdir", panel, _remote_query(node, instance, target=path), {"target": path}, False, verbose, "目录已创建")


@image_app.command("list")
def image_list(panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("GET", "/api/environment/images", panel, None, None, as_json, verbose, "镜像列表")


@image_app.command("containers")
def image_containers(panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("GET", "/api/environment/containers", panel, None, None, as_json, verbose, "容器列表")


@image_app.command("networks")
def image_networks(panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    try:
        with _client(panel) as client:
            try:
                data = client.get("/api/environment/networkModes")
            except ApiError:
                data = client.get("/api/environment/network")
        _show(data, as_json, "网络模式")
    except Exception as exc:
        _handle_error(exc, verbose)


@image_app.command("create")
def image_create(body: Annotated[str, typer.Option("--body", help="JSON or @file")], panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("POST", "/api/environment/image", panel, None, body, as_json, verbose, "镜像创建任务已提交")


@image_app.command("progress")
def image_progress(panel: PanelOpt = None, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    _generic("GET", "/api/environment/progress", panel, None, None, as_json, verbose, "镜像任务进度")


@raw_app.command("request")
def raw_request(
    method: str,
    path: str,
    query: Annotated[list[str] | None, typer.Option("--query", "-q", help="k=v query item")] = None,
    body: Annotated[str | None, typer.Option("--body", help="JSON or @file")] = None,
    panel: PanelOpt = None,
    yes: YesOpt = False,
    as_json: JsonOpt = False,
    verbose: VerboseOpt = False,
) -> None:
    try:
        ref = get_panel(panel)
        method = method.upper()
        if method == "DELETE":
            _confirm("raw DELETE 请求", f"面板 {ref.alias}, {method} {path}", yes)
        with McsmClient(ref) as client:
            data = client.request(method, path, query=_parse_pairs(query), body=_parse_body(body))
        _show(data, as_json, "Raw 结果")
    except Exception as exc:
        _handle_error(exc, verbose)


@report_app.command("nodes")
def report_nodes(panel: PanelOpt = None, all_panels: Annotated[bool, typer.Option("--all-panels")] = False, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    try:
        rows: list[dict[str, Any]] = []
        for ref in iter_panels(all_panels, panel):
            with McsmClient(ref) as client:
                for item in _as_list(client.get("/api/service/remote_services")):
                    row = summarize_node(item)
                    row["面板"] = ref.alias
                    rows.append(row)
        if as_json:
            print_json(rows)
        else:
            table("节点巡检", ["面板", "名称", "UUID", "在线", "版本", "实例", "运行", "CPU", "内存"], rows)
    except Exception as exc:
        _handle_error(exc, verbose)


@report_app.command("instances")
def report_instances(panel: PanelOpt = None, all_panels: Annotated[bool, typer.Option("--all-panels")] = False, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    try:
        rows: list[dict[str, Any]] = []
        for ref in iter_panels(all_panels, panel):
            with McsmClient(ref) as client:
                for item in _as_list(client.get("/api/service/remote_service_instances")):
                    row = summarize_instance(item)
                    row["面板"] = ref.alias
                    row["节点"] = item.get("daemonId") or item.get("remote_uuid") or item.get("remoteUuid") or ""
                    rows.append(row)
        if as_json:
            print_json(rows)
        else:
            table("实例巡检", ["面板", "节点", "名称", "UUID", "状态", "在线", "版本", "CPU", "内存"], rows)
    except Exception as exc:
        _handle_error(exc, verbose)


@report_app.command("problems")
def report_problems(panel: PanelOpt = None, all_panels: Annotated[bool, typer.Option("--all-panels")] = False, as_json: JsonOpt = False, verbose: VerboseOpt = False) -> None:
    try:
        problems: list[dict[str, Any]] = []
        for ref in iter_panels(all_panels, panel):
            with McsmClient(ref) as client:
                for node in _as_list(client.get("/api/service/remote_services")):
                    n = summarize_node(node)
                    if n["在线"] != "是":
                        problems.append({"面板": ref.alias, "类型": "离线节点", "对象": n["名称"], "说明": n["UUID"]})
                for inst in _as_list(client.get("/api/service/remote_service_instances")):
                    status = status_name(inst.get("status"))
                    if status in {"忙碌", "停止中", "启动中", "未知"}:
                        problems.append({"面板": ref.alias, "类型": "实例状态异常", "对象": inst.get("nickname") or inst.get("uuid", ""), "说明": status})
                    if inst.get("playerCount") in (None, -1):
                        problems.append({"面板": ref.alias, "类型": "玩家数不可用", "对象": inst.get("nickname") or inst.get("uuid", ""), "说明": "playerCount 不可用"})
        if as_json:
            print_json(problems)
        elif problems:
            table("问题巡检", ["面板", "类型", "对象", "说明"], problems)
        else:
            ok("未发现明显问题")
    except Exception as exc:
        _handle_error(exc, verbose)


@batch_app.command("start")
def batch_start(targets: Annotated[Path, typer.Option("--targets")], panel: PanelOpt = None, dry_run: Annotated[bool, typer.Option("--dry-run")] = False, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _batch("启动实例", "/api/protected_instance/open", targets, panel, dry_run, yes, verbose)


@batch_app.command("stop")
def batch_stop(targets: Annotated[Path, typer.Option("--targets")], panel: PanelOpt = None, dry_run: Annotated[bool, typer.Option("--dry-run")] = False, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _batch("停止实例", "/api/protected_instance/stop", targets, panel, dry_run, yes, verbose)


@batch_app.command("restart")
def batch_restart(targets: Annotated[Path, typer.Option("--targets")], panel: PanelOpt = None, dry_run: Annotated[bool, typer.Option("--dry-run")] = False, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _batch("重启实例", "/api/protected_instance/restart", targets, panel, dry_run, yes, verbose)


@batch_app.command("kill")
def batch_kill(targets: Annotated[Path, typer.Option("--targets")], panel: PanelOpt = None, dry_run: Annotated[bool, typer.Option("--dry-run")] = False, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _batch("强制结束实例", "/api/protected_instance/kill", targets, panel, dry_run, yes, verbose)


@batch_app.command("command")
def batch_command(targets: Annotated[Path, typer.Option("--targets")], command: Annotated[str, typer.Option("--command")], panel: PanelOpt = None, dry_run: Annotated[bool, typer.Option("--dry-run")] = False, yes: YesOpt = False, verbose: VerboseOpt = False) -> None:
    _batch("批量发送命令", "/api/protected_instance/command", targets, panel, dry_run, yes, verbose, command=command)


def _generic(method: str, path: str, panel: str | None, query: dict[str, Any] | None, body: Any, as_json: bool, verbose: bool, title: str) -> None:
    try:
        payload = _parse_body(body) if isinstance(body, str) else body
        with _client(panel) as client:
            data = client.request(method, path, query=query, body=payload)
        if as_json or isinstance(data, (dict, list)):
            _show(data, as_json, title)
        else:
            ok(title)
    except Exception as exc:
        _handle_error(exc, verbose)


def _action_instance(message: str, method: str, path: str, node: str, instance: str, panel: str | None, verbose: bool, **extra: Any) -> None:
    try:
        with _client(panel) as client:
            client.request(method, path, query=_remote_query(node, instance, **extra))
        ok(message)
    except Exception as exc:
        _handle_error(exc, verbose)


def _danger_instance(action: str, method: str, path: str, node: str, instance: str, panel: str | None, yes: bool, verbose: bool, body: str | None = None) -> None:
    try:
        ref = get_panel(panel)
        _confirm(action, f"面板 {ref.alias}, 节点 {node}, 实例 {instance}", yes)
        with McsmClient(ref) as client:
            client.request(method, path, query=_remote_query(node, instance), body=_parse_body(body))
        ok(f"{action} 已执行")
    except Exception as exc:
        _handle_error(exc, verbose)


def _batch(action: str, endpoint: str, targets_file: Path, panel: str | None, dry_run: bool, yes: bool, verbose: bool, **extra: Any) -> None:
    try:
        targets = json.loads(targets_file.read_text(encoding="utf-8"))
        if not isinstance(targets, list):
            raise ConfigError("targets.json 需要是数组，每项包含 node 和 instance")
        ref = get_panel(panel)
        summary = f"面板 {ref.alias}, 目标 {len(targets)} 个"
        if dry_run:
            ok(f"Dry run: {action} 将影响 {len(targets)} 个实例")
            return
        _confirm(action, summary, yes)
        rows: list[dict[str, Any]] = []
        with McsmClient(ref) as client:
            for target in targets:
                node = target.get("node") or target.get("remote_uuid")
                instance = target.get("instance") or target.get("uuid")
                try:
                    client.get(endpoint, query=_remote_query(node, instance, **extra))
                    rows.append({"node": node, "instance": instance, "result": "成功"})
                except Exception as exc:
                    rows.append({"node": node, "instance": instance, "result": f"失败: {exc}"})
        table(action, ["node", "instance", "result"], rows)
    except Exception as exc:
        _handle_error(exc, verbose)


def _as_list(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        for key in ("data", "items", "list", "instances", "remote", "remoteServices"):
            value = data.get(key)
            if isinstance(value, list):
                return [x for x in value if isinstance(x, dict)]
    return []


def _parse_body_lenient(value: str) -> Any:
    if value.startswith("@"):
        return Path(value[1:]).read_text(encoding="utf-8")
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


if __name__ == "__main__":
    main()
