# -*- coding:utf-8 -*-
# @Time    : 2026-12-08
# @File    : tests/test_local_delivery.py
# ****************************
"""交付前的本地可运行性测试。

覆盖三件事：
1. mockapi/server.py 能从 PyDemo/page 的用例数据还原全部 5 个接口；
2. MOCK_DB=1 时 check_db 不触碰真实数据库（本地无 MySQL/ES/Solr/HBase）；
3. startup.py 把 -k 与 pattern 作为两个独立 argv 传给 pytest。
"""
import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

EXPECTED_ROUTES = {
    ('POST', '/api/perRelated/addAudltCard'),
    ('POST', '/api/register/addOrUpCurBact'),
    ('POST', '/api/register/findParam'),
    ('POST', '/api/register/getAdultCurbactList'),
    ('POST', '/api/register/initCanSelInfo'),
}


def test_mock_routes_cover_all_cases():
    from mockapi.server import load_routes

    routes = load_routes()
    assert set(routes) == EXPECTED_ROUTES


def test_mock_routes_body_shape():
    from mockapi.server import load_routes

    routes = load_routes()
    body = routes[('POST', '/api/register/initCanSelInfo')]
    assert isinstance(body, dict)
    assert {'success', 'code', 'msg', 'data'} <= set(body)

    inline_body = routes[('POST', '/api/register/findParam')]
    assert isinstance(inline_body, dict)
    assert {'success', 'code', 'msg', 'data', 'callTime'} <= set(inline_body)


def test_check_db_mock_mode_does_not_touch_database(monkeypatch):
    monkeypatch.setenv('MOCK_DB', '1')
    from comm.unit.checkResult import check_result

    case_data = {
        'check_body': {'check_type': 'no_check', 'expected_code': 200, 'expected_result': None},
        'check_db': [
            {
                'check_type': 'mysql',
                'execute_sql': "select * from TD_ADULT where ADULT_CODE='3202112002'",
                'expected_result': [{'ADULT_CODE': '3202112002'}],
            },
            {
                'check_type': 'solr',
                'execute_sql': "select * from adultsolr320000 where adultName='AUTO99'",
                'expected_result': [{'adultName': 'AUTO99'}],
            },
        ],
    }
    # 没有安装 pymysql/pysolr，也没有对应服务；MOCK_DB=1 应短路数据库查询并通过校验
    check_result(case_data, 200, {})


def test_startup_pattern_flag_is_passed_as_two_tokens():
    with open(os.path.join(ROOT_DIR, 'startup.py'), 'r', encoding='utf-8') as fr:
        source = fr.read()
    # pytest 的 -k 需要 "-k" 与 pattern 两个独立参数，拼成一个字符串会被判为未知参数
    assert "'-k ' +" not in source
    assert "'-k'," in source
