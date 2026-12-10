# Tests

Run `python3 -m unittest discover -v` from the project directory. The suite opens temporary stores and does not require the deployed API.

Where pytest is already available, `pytest -q` may run the same unittest-compatible suite. Deployment and the standard-library test runner require no package installation. Use `python3 -m app demo` to replay the domain example as a JSON document.

供刊接口的性能在于 `club-supply`/`club-coverage` 的纯查询：不带场次时走只读事务、不写审计事件。`tests/test_stall.py` 覆盖两社选刊、空刊、授权范围、并发取书不重叠、重试幂等，以及 256 本中文刊（251 本空刊）连续 40 次查询 p95 不超过 4 毫秒。
