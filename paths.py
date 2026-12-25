# -*- coding: utf-8 -*-
"""运行期路径：区分"源码运行"和"PyInstaller 打包后的 exe"两种情况。"""
import os
import sys


def is_frozen():
    return bool(getattr(sys, 'frozen', False))


def resource_base():
    """只读资源根目录（数据文件）。打包后指向解包临时目录。"""
    meipass = getattr(sys, '_MEIPASS', None)
    if meipass:
        return meipass
    return os.path.dirname(os.path.abspath(__file__))


def data_file(name):
    return os.path.join(resource_base(), 'data', name)


def user_dir():
    r"""可写目录：%APPDATA%\IdleHelper，用于保存方案等用户数据。"""
    base = os.environ.get('APPDATA') or os.path.expanduser('~')
    d = os.path.join(base, 'IdleHelper')
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        d = os.path.expanduser('~')
    return d
