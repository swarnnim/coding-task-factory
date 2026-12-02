FROM python:3.12-slim

# Entire click starter repo, pinned at base commit
# cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 (tag 8.5.1).
COPY click-8.5.1 /app
WORKDIR /app

# Test tooling is installed at image build time only; evaluation runs
# offline. click itself is NOT pip-installed: the agent edits /app/src
# and PYTHONPATH points at it, so edits take effect immediately.
# A minimal dist-info stub lets importlib.metadata report click 8.5.1
# (one upstream test reads it) without installing the package.
RUN pip install --no-cache-dir "pytest==8.3.4" \
    && python -c "import sysconfig, pathlib; p = pathlib.Path(sysconfig.get_paths()['purelib']) / 'click-8.5.1.dist-info'; p.mkdir(exist_ok=True); (p / 'METADATA').write_text('Metadata-Version: 2.1\nName: click\nVersion: 8.5.1\n'); (p / 'RECORD').write_text('')"

ENV PYTHONPATH=/app/src
ENV PYTHONDONTWRITEBYTECODE=1
