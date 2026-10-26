import inspect

import pytest

from typing import get_type_hints, Any

from collections.abc import Callable
from cfglock import validator


def helper_sig_class(name_class: validator.ValidationContext) -> dict[str, Any]:
    """
    Retrive the signature of a class.
    """

    return get_type_hints(name_class)


# TODO: simplifly the logic for this one perhaps
def helper_sig_def(name_def):
    """
    Retrive parameters and signature of a defintion.
    """
    # new_sig = get_type_hints(name_def)
    sig = inspect.signature(name_def)

    params = sig.parameters.items()

    print("EXAMPLE", get_type_hints(name_def))
    print("SIG", sig)
    print("PARAMS", params)

    return params, sig


def test_sig_context() -> None:

    val_context_sig = helper_sig_class(name_class=validator.ValidationContext)
    sig_list = ["new_path", "current_path", "order_matters"]

    assert all(key in val_context_sig for key in sig_list)
    assert ("new_path", str) in val_context_sig.items()
    assert ("current_path", str) in val_context_sig.items()


name_defs: list[Callable] = [
    validator.walk_yaml_with_no_order,
    validator.walk_yaml_in_order,
]


@pytest.mark.parametrize(
    "name_def", name_defs, ids=["Signature without order", "Signature with order"]
)
def test_sig_walk_n_order(name_def: list[Callable]) -> None:

    walk_n_order_sig, sig = helper_sig_def(name_def=name_def)

    param_list = ["current_data", "new_data", "context", "depth"]

    sig_obj = sig.parameters["context"]
    dict_walk_n_order = dict(walk_n_order_sig)

    assert all(param in sig.parameters for param in param_list)
    assert ("context", sig_obj) in dict_walk_n_order.items()


name_defs: list[Callable] = [
    validator.accept_new_keys,
    validator.accept_new_value,
]


@pytest.mark.parametrize(
    "name_def",
    name_defs,
    ids=[
        "check signature of accepting new keys",
        "check signature for accepting new values",
    ],
)
def test_accept_new_value_and_keys(name_def) -> None:
    accept_new, sig = helper_sig_def(name_def)

    sig_list_keys = ["current_key", "new_key", "context"]
    sig_list_value = ["current_value", "new_value", "context"]

    expected_params = []
    # change sig. list based on which function we are trying to receive
    if name_def.__name__ == "accept_new_keys":
        expected_params.extend(sig_list_keys)
    elif name_def.__name__ == "accept_new_value":
        expected_params.extend(sig_list_value)

    dict_accept = dict(accept_new)
    sig_obj = sig.parameters["context"]

    # TODO: fix to use something like: sig.parameters.get("context").annotation.__name__, later sine we dont need to actually create a dict here!
    # more docs in: "https://docs.python.org/3/tutorial/controlflow.html#special-parameters" "function annotations"
    assert all(param in sig.parameters for param in expected_params)
    assert ("context", sig_obj) in dict_accept.items()
