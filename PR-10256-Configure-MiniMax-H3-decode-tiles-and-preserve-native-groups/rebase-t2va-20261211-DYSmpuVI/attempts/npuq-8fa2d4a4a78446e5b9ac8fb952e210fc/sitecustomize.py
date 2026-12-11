import os

if os.environ.get("PR10256_API_COMPAT") == "1":
    from api_compat import install as install_api_compat

    install_api_compat()

if os.environ.get("PR10256_CAPTURE_HOOKS") == "1":
    from capture_hooks import install

    install()
