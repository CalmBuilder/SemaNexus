"""
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : test_catalog_gateway.py
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0

"""

from semanexus.retrieval.kumo.catalog_gateway import catalog_payload, create_app


def test_catalog_payload_removes_only_reserved_inference_config() -> None:
    body = {
        "model": "kumo-relational",
        "inference": {
            "run_mode": "fast",
            "use_prediction_time": False,
            "inference_config": {"num_estimators": 1},
        },
    }

    assert catalog_payload(body) == {
        "model": "kumo-relational",
        "inference": {
            "run_mode": "fast",
            "use_prediction_time": False,
        },
    }


def test_gateway_advertises_the_relational_model() -> None:
    paths = {route.path for route in create_app().routes}

    assert "/v1/health/ready" in paths
    assert "/v1/models" in paths
    assert "/v1/sessions" in paths
    assert "/v1/predictions" in paths
