#!/bin/bash
# Startet den GhidraMCP-Headless-Server (nur lokal erreichbar, Port 8089).
# Claude spricht ihn über den MCP-Server "ghidra" (bridge-mcp-ghidra) an.
set -e
PROJEKT="$(cd "$(dirname "$0")/.." && pwd)"
GHIDRA_HOME="${GHIDRA_HOME:-$HOME/tools/ghidra_12.1.3_PUBLIC}"
JAVA_HOME="${JAVA_HOME:-$HOME/tools/jdk-21.0.12.1+1}"
PLUGIN_JAR="$HOME/.config/ghidra/ghidra_12.1.3_PUBLIC/Extensions/GhidraMCP/lib/GhidraMCP-6.0.0.jar"

# Dateizugriffe des Servers auf den Ghidra-Ordner des Projekts beschränken
export GHIDRA_MCP_FILE_ROOT="$PROJEKT/ghidra"

CP="$PLUGIN_JAR"
for jar in "$GHIDRA_HOME"/Ghidra/{Framework,Features,Processors,Debug}/*/lib/*.jar; do
    CP="$CP:$jar"
done

exec "$JAVA_HOME/bin/java" -Xmx6g -XX:+UseG1GC \
    -Dghidra.home="$GHIDRA_HOME" -Dapplication.name=GhidraMCP \
    -classpath "$CP" com.xebyte.headless.GhidraMCPHeadlessServer \
    --port 8089 --bind 127.0.0.1 "$@"
