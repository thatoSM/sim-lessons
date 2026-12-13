#!/usr/bin/env bash
# Lesson 0 (Ubuntu side): installs ROS 2 Jazzy + Gazebo Harmonic.
# Run inside Ubuntu 24.04:  bash install_ros2.sh
# Safe to re-run: every step checks whether it is already done.
set -euo pipefail

if ! grep -q 'VERSION_ID="24.04"' /etc/os-release; then
  echo "This script is for Ubuntu 24.04 only." >&2
  exit 1
fi

echo "[1/6] Setting locale to UTF-8 ..."
sudo apt-get update
sudo apt-get install -y locales
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8

echo "[2/6] Enabling the 'universe' software source ..."
sudo apt-get install -y software-properties-common curl
sudo add-apt-repository -y universe

echo "[3/6] Adding the official ROS 2 apt source ..."
if ! dpkg -s ros2-apt-source >/dev/null 2>&1; then
  ROS_APT_SOURCE_VERSION=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | grep -F "tag_name" | awk -F'"' '{print $4}')
  curl -L -o /tmp/ros2-apt-source.deb \
    "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.$(. /etc/os-release && echo "${UBUNTU_CODENAME:-${VERSION_CODENAME}}")_all.deb"
  sudo dpkg -i /tmp/ros2-apt-source.deb
else
  echo "      already added."
fi

echo "[4/6] Installing ROS 2 Jazzy desktop, Gazebo Harmonic bridge and dev tools (big download, be patient) ..."
sudo apt-get update
sudo apt-get upgrade -y
# WHY: ros-jazzy-ros-gz pulls in Gazebo Harmonic, the version that pairs with Jazzy
sudo apt-get install -y ros-jazzy-desktop ros-jazzy-ros-gz ros-dev-tools

echo "[5/6] Setting up rosdep ..."
if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then
  sudo rosdep init
else
  echo "      rosdep already initialised."
fi
rosdep update

echo "[6/6] Adding ROS 2 to your shell startup (~/.bashrc) ..."
LINE="source /opt/ros/jazzy/setup.bash"
grep -qxF "$LINE" ~/.bashrc || echo "$LINE" >> ~/.bashrc

echo ""
echo "Done! Close this Ubuntu window and open a new one, then run:"
echo "  ros2 --help"
echo "Then follow LESSON_0.md, Part 5 to verify."
