import os

if os.environ.get("PR10256_CAPTURE_HOOKS") == "1":
    from capture_hooks import install

    install()
