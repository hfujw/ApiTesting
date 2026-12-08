# -*- coding:utf-8 -*-
# @Time    : 2026-12-08
# @File    : mock/server.py
# ****************************
"""PyDemo 被测接口的本地 mock 服务（仅用标准库）。

原项目 PyDemo 的用例指向 127.0.0.1:20037 的内网业务系统，脱离内网后无法运行。
本脚本从 PyDemo/page 下的用例 yaml 与 *_response.json 抓包数据中还原每个接口的
期望返回体，并在本地起一个 HTTP 服务，让框架可以完整跑通"发请求 -> 校验返回"链路。

用法：
    python mock/server.py             # 默认 127.0.0.1:20037
    python mock/server.py --port 20037
"""
import argparse
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import yaml

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE_DIR = os.path.join(ROOT_DIR, 'PyDemo', 'page')


def _load_expected_body(module_dir, case):
    """读取用例的期望返回体。

    expected_result 有两种形态：直接内联的 dict，或指向 *_response.json 文件名。
    """
    expected = case['check_body']['expected_result']
    if not isinstance(expected, str):
        return expected

    file_path = os.path.join(module_dir, expected)
    with open(file_path, 'r', encoding='utf-8') as fr:
        body_list = json.load(fr)
    summary = case.get('summary')
    for item in body_list:
        if item.get('summary') == summary:
            return item.get('body')
    # 文件里只有一条且 summary 对不上时，退化为第一条
    return body_list[0].get('body') if body_list else None


def load_routes():
    """扫描 page 目录，构建 {(method, address): response_body} 路由表。"""
    routes = {}
    if not os.path.isdir(PAGE_DIR):
        raise SystemExit('未找到用例目录: %s' % PAGE_DIR)

    for dirpath, _, filenames in os.walk(PAGE_DIR):
        for filename in filenames:
            if not filename.endswith('.yaml'):
                continue
            yaml_path = os.path.join(dirpath, filename)
            with open(yaml_path, 'r', encoding='utf-8') as fr:
                case_data = yaml.safe_load(fr)
            test_info = case_data.get('test_info') or {}
            cases = case_data.get('test_case') or []
            if not test_info or not cases:
                continue
            body = _load_expected_body(dirpath, cases[0])
            key = (str(test_info.get('method', 'POST')).upper(), test_info.get('address'))
            routes[key] = body
            print('[mock] 注册路由 %-6s %-45s <= %s' % (key[0], key[1], filename))
    return routes


class MockHandler(BaseHTTPRequestHandler):
    routes = {}
    server_version = 'ApiTestingMock/1.0'

    def _write_json(self, payload, status=200):
        raw = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json;charset=UTF-8')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _handle(self, method):
        path = self.path.split('?')[0]
        body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        payload = self.routes.get((method, path))
        if payload is None:
            print('[mock] %-6s %-45s -> 404 未注册' % (method, path))
            self._write_json({'success': False, 'code': 404, 'msg': 'mock 未注册该接口', 'data': None}, 404)
            return
        print('[mock] %-6s %-45s -> 200 (%d bytes request)' % (method, path, len(body)))
        self._write_json(payload)

    def do_GET(self):
        self._handle('GET')

    def do_POST(self):
        self._handle('POST')

    def do_PUT(self):
        self._handle('PUT')

    def do_DELETE(self):
        self._handle('DELETE')

    def log_message(self, fmt, *args):
        # 默认访问日志过于啰嗦，统一交给 _handle 打印
        pass


def serve(host='127.0.0.1', port=20037):
    MockHandler.routes = load_routes()
    try:
        httpd = ThreadingHTTPServer((host, port), MockHandler)
    except OSError as exc:
        raise SystemExit('[mock] 无法监听 %s:%s -> %s\n'
                         '端口可能已被占用，请先释放端口或用 --port 指定其它端口。' % (host, port, exc))
    print('[mock] 已监听 http://%s:%s ，共 %d 个接口，Ctrl+C 停止' % (host, port, len(MockHandler.routes)))
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print('\n[mock] 已停止')
    finally:
        httpd.server_close()
    return httpd


def main(argv=None):
    parser = argparse.ArgumentParser(description='PyDemo 接口 mock 服务')
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=20037)
    args = parser.parse_args(argv)
    serve(args.host, args.port)


if __name__ == '__main__':
    sys.exit(main())
