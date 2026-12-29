blood := env_var_or_default("BLOOD", "blood")

default:
    @just --list

setup:
    {{ blood }} --frozen pkg fetch

check:
    {{ blood }} --frozen check
    {{ blood }} --frozen lint
    just test

test *args:
    time {{ blood }} --frozen test --engine native {{ args }}

test-affected base:
    #!/usr/bin/env bash
    set -euo pipefail
    if git diff --quiet {{ quote(base) }} -- '*.blood' package.lock tests justfile; then
        echo 'No library, fixture, or test inputs changed.'
    else
        echo 'Running the dependency library suite because a package or test input changed.'
        just test
    fi
