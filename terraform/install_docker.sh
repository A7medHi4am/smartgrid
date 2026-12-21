#!/bin/bash
# Installs Docker + compose plugin on Ubuntu 22.04 (cloud-agnostic: works as user-data on AWS/Azure/GCP)
set -e
apt-get update -y
apt-get install -y docker.io docker-compose-v2 rsync
systemctl enable --now docker
usermod -aG docker ubuntu
