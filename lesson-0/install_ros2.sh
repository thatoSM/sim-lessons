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
  # WHY: following the redirect of /releases/latest avoids the GitHub API, which refuses
  # anonymous callers after 60 requests an hour (WSL users often share one IP)
  ROS_APT_SOURCE_VERSION=$(curl -fsSL -o /dev/null -w '%{url_effective}' https://github.com/ros-infrastructure/ros-apt-source/releases/latest | awk -F/ '{print $NF}')
  if [ -z "$ROS_APT_SOURCE_VERSION" ] || [ "$ROS_APT_SOURCE_VERSION" = "latest" ]; then
    echo "Could not find the latest ros-apt-source version. Check your internet and run this script again." >&2
    exit 1
  fi
  # -f makes curl fail on a 404 instead of saving an error page as a .deb
  curl -fL -o /tmp/ros2-apt-source.deb \
    "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.noble_all.deb" \
    || { echo "Download of ros2-apt-source ${ROS_APT_SOURCE_VERSION} failed. Check your internet and run this script again." >&2; exit 1; }
  sudo dpkg -i /tmp/ros2-apt-source.deb
else
  echo "      already added."
fi

# WHY: the ROS docs warn that ros-dev-tools can fail to install if noble-updates is missing
if ! grep -rqs 'noble-updates' /etc/apt/sources.list /etc/apt/sources.list.d/; then
  echo "Your Ubuntu apt sources lack 'noble-updates'. See the warning in the ROS 2 Jazzy install guide (ros-dev-tools section), fix it, then run this script again." >&2
  exit 1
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
