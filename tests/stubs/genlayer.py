"""Minimal stub of the `genlayer` module for LOCAL (CPython) testing only.

This stub lets the contract module be imported and its deterministic logic
exercised under plain pytest. It does NOT emulate GenVM consensus: nondet
calls return canned values configured by the tests.

Never use this stub on-chain; the real `genlayer` package runs inside GenVM.
"""

import json


class _U(int):
    def __new__(cls, v=0):
        return super().__new__(cls, int(v))


class u32(_U):
    pass


class u64(_U):
    pass


class u256(_U):
    pass


class Address(str):
    def __new__(cls, v="0x0000000000000000000000000000000000000000"):
        return super().__new__(cls, v)

    @property
    def as_hex(self):
        return str(self)

    @property
    def as_bytes(self):
        return bytes.fromhex(str(self)[2:])


class _GenericAlias:
    """Lets DynArray[u256] / TreeMap[k, v] annotations evaluate."""

    def __class_getitem__(cls, item):
        return cls


class DynArray(_GenericAlias, list):
    pass


class TreeMap(_GenericAlias, dict):
    pass


class _VM:
    class UserError(Exception):
        pass

    @staticmethod
    def run_nondet(leader, validator):
        result = leader()
        ok = validator(result)
        if not ok:
            raise _VM.UserError("validator disagreed")
        return result

    @staticmethod
    def run_nondet_unsafe(leader, validator):
        return _VM.run_nondet(leader, validator)


class _NondetWeb:
    @staticmethod
    def get(url):
        raise NotImplementedError("web.get is not stubbed")

    @staticmethod
    def render(url, mode="text"):
        raise NotImplementedError("web.render is not stubbed")


class _Nondet:
    web = _NondetWeb()
    exec_prompt = staticmethod(lambda prompt, **kw: '{"verdict": "sound", "reason": "stub"}')


class _EqPrinciple:
    @staticmethod
    def strict_eq(fn):
        return fn()

    @staticmethod
    def prompt_comparative(fn, principle):
        return fn()

    @staticmethod
    def prompt_non_comparative(fn, task, criteria):
        return fn()


class _Public:
    @staticmethod
    def view(fn):
        return fn

    @staticmethod
    def write(fn):
        return fn


class _Message:
    sender_address = Address("0x9a84f56EAf9cbd357f2698f7BDEf645319d80cC7")


class _Storage:
    allow = staticmethod(lambda cls: cls)


def allow_storage(cls):
    return cls


class _GL:
    Contract = object
    public = _Public()
    vm = _VM()
    nondet = _Nondet()
    eq_principle = _EqPrinciple()
    message = _Message()
    storage = _Storage()


gl = _GL()

__all__ = [
    "gl",
    "u32",
    "u64",
    "u256",
    "Address",
    "TreeMap",
    "DynArray",
    "allow_storage",
]
