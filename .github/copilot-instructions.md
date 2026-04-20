# Workflow

The environment variable `DEPS_IMAGE` contains the Docker image with all dependencies pre-installed.
**All project code and tests MUST run inside this container:**

```bash
docker run --rm -v "$(pwd):/repo" -w /repo "$DEPS_IMAGE" python3 -m pytest tests/test_cli.py::test_echo_unknown_extension_error tests/test_cli.py::test_local_extension tests/test_cli.py::test_local_extension_not_available tests/test_custom_extensions_in_hooks.py::test_hook_with_extension[post_gen_hook] tests/test_custom_extensions_in_hooks.py::test_hook_with_extension[pre_gen_hook] tests/test_environment.py::test_env_should_raise_for_unknown_extension -xvs
```

Do NOT `pip install` on the host — the container already has everything.
Make sure all tests passed after making changes.
