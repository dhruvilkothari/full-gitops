#!/usr/bin/env bash
set -eu
lab="$HOME/jenkins-lab"
mkdir -p "$lab/home"
export JENKINS_HOME="$lab/home"
listen_address="$(hostname -I | awk '{print $1}')"
test -n "$listen_address"
exec java -jar "$lab/jenkins.war" --httpListenAddress="$listen_address" --httpPort=8080 >> "$lab/jenkins.log" 2>&1
