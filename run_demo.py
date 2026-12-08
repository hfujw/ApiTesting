# -*- coding:utf-8 -*-
# @Time    : 2026-12-08
# @File    : run_demo.py
# ****************************
"""一键本地演示：启动 mock 服务 -> 跑 startup.py 全链路 -> 关闭 mock。

用法：
    python run_demo.py

说明：
    - 本机没有原项目依赖的内网业务系统，mockapi/server.py 用抓包数据回放接口返回；
    - MOCK_DB=1 让 addAudltCard 的数据库校验走期望值回填（本地没有 MySQL/ES/Solr/HBase）；
    - 两者都只用于本地演示，真实联调时请不要设置 MOCK_DB，并让 mock 服务停掉。
"""
import os
import socket
import subprocess
import sys
import time

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
HOST = '127.0.0.1'
PORT = 20037


def wait_port(host, port, timeout=15.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.2)
            if sock.connect_ex((host, port)) == 0:
                return True
        time.sleep(0.2)
    return False


def main():
    env = dict(os.environ)
    env['MOCK_DB'] = '1'
    env.setdefault('PYTHONIOENCODING', 'utf-8')

    mock_proc = subprocess.Popen(
        [sys.executable, os.path.join(ROOT_DIR, 'mockapi', 'server.py'), '--port', str(PORT)],
        cwd=ROOT_DIR,
        env=env,
    )
    try:
        if not wait_port(HOST, PORT):
            print('[demo] mock 服务未能在 %ss 内启动，请检查端口 %s 是否被占用' % (15, PORT))
            return 1
        print('[demo] mock 已就绪，开始执行全链路测试')
        return subprocess.call([sys.executable, os.path.join(ROOT_DIR, 'startup.py')], cwd=ROOT_DIR, env=env)
    finally:
        mock_proc.terminate()
        try:
            mock_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            mock_proc.kill()
        print('[demo] mock 已停止')


if __name__ == '__main__':
    sys.exit(main())
