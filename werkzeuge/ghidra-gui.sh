#!/bin/bash
# Startet die Ghidra-Oberfläche mit dem JDK aus ~/tools.
export JAVA_HOME="${JAVA_HOME:-$HOME/tools/jdk-21.0.12.1+1}"
export PATH="$JAVA_HOME/bin:$PATH"
exec "$HOME/tools/ghidra_12.1.3_PUBLIC/ghidraRun" "$@"
