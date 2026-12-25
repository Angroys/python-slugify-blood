#!/bin/sh
# Builds slugify_blood/libslugblood.dylib. Set BLOOD to the Blood 0.0.23 compiler.
set -e
cd "$(dirname "$0")/src"
BLOOD_DB="${BLOOD_DB:-$PWD/../db}" "${BLOOD:-blood}" build slugblood --emit cdylib --emit-header ../slugblood.h -o ../slugify_blood/libslugblood.dylib "$@"
