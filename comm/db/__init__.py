# -*- coding:utf-8 -*-
# @Time    : 2021/03/09
# @Author  : Leo Zhang
# @File    : __init__.py
# **************************
"""数据库查询客户端加载入口。

原实现只要 dbConfig.yml 里配了对应段就无条件 import（pymysql/pysolr/phoenixdb/elasticsearch），
缺少任意一个依赖都会让整个 comm.db 导入失败。这里改为按段探测 + 降级：
未安装依赖时保留一个占位函数，调用时给出可执行的提示，而不是在 import 阶段炸掉。
"""
import logging

from config import read_yaml_data, DB_CONFIG, PROJECT_NAME

DC = read_yaml_data(DB_CONFIG)[PROJECT_NAME]


def _unavailable(module_name, dependency):
    """生成一个调用时才报错的占位函数/类，避免 import 阶段失败。"""

    def _raise(*args, **kwargs):
        raise ImportError(
            '数据库校验依赖 %s（%s）未安装，无法执行真实查询；'
            '本地无数据库演示请设置环境变量 MOCK_DB=1。'
            % (dependency, module_name))

    return _raise


try:
    if 'solr_info' in DC:
        from .querySolr import search_solr
except ImportError as exc:
    logging.warning('跳过 Solr 客户端加载：%s', exc)
    search_solr = _unavailable('.querySolr', 'pysolr')

try:
    if 'hbase_info' in DC:
        from .queryHBase import PhoenixServer
except ImportError as exc:
    logging.warning('跳过 HBase 客户端加载：%s', exc)
    PhoenixServer = _unavailable('.queryHBase', 'phoenixdb')

try:
    if 'es_info' in DC:
        from .queryES import elastic_search
except ImportError as exc:
    logging.warning('跳过 ES 客户端加载：%s', exc)
    elastic_search = _unavailable('.queryES', 'elasticsearch')

try:
    if 'mysql_info' in DC:
        from .queryMysql import MysqlServer
except ImportError as exc:
    logging.warning('跳过 MySQL 客户端加载：%s', exc)
    MysqlServer = _unavailable('.queryMysql', 'pymysql')

try:
    if 'redis_info' in DC:
        from .queryRedis import exec_redis
except ImportError as exc:
    logging.warning('跳过 Redis 客户端加载：%s', exc)
    exec_redis = _unavailable('.queryRedis', 'redis')
