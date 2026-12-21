#!/usr/bin/env bash
set -e

THIS_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"

function load-dotenv {
  if [ -f "$THIS_DIR/.env" ]; then
    while read -r line; do
      export "$line"
    done < <(grep -v '^#' "$THIS_DIR/.env" | grep -v '^$')
  fi
}
function install {
    uv sync
}

function clean {
  rm -rf "$THIS_DIR/dist" "$THIS_DIR/build"
  find "$THIS_DIR" \
    -type d \
    \( \
      -name "*cache*" \
      -o -name "*.dist-info" \
      -o -name "*.egg-info" \
    \) \
    -not -path "$THIS_DIR/.venv/*" \
    -exec rm -rf {} +
}

function build {
  uv build "$THIS_DIR"
}

function publish:test {
  load-dotenv
  uv run --with twine twine upload "$THIS_DIR/dist/*" \
    --repository testpypi \
    --username __token__ \
    --password "$TEST_PYPI_TOKEN" \
    --verbose
}

function publish:prod {
    load-dotenv
    uv run --with twine twine upload "$THIS_DIR/dist/*" \
        --repository pypi \
        --username __token__ \
        --password "${PROD_PYPI_TOKEN:-$TWINE_PASSWORD}"
}

function publish {
  publish:test
}

function release:test {
  clean
  build
  publish:test
}

function release:prod {
  clean
  build
  publish:prod
}

function release {
  release:test
}

function default {
  release:test
}


function lint:ci {
  uv run ruff check .
  uv run ruff format --check .
}


"${@:-default}"

