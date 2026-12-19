# Lesson 0: Set up your robot lab

By the end you will have ROS 2 Jazzy and Gazebo running on your Windows PC.
Time: about 1 hour, mostly downloads. Cost: free.

> **Honest note:** these scripts were written without being run on a real Windows PC. If a step fails, see "Common problems" at the bottom.

## Part 1: The ideas (plain language)

- **WSL** (Windows Subsystem for Linux): a small Linux computer that lives inside Windows. Robot software is built for Linux, so we run it here.
- **Ubuntu 24.04**: the flavour of Linux we install in WSL. ROS 2 Jazzy needs exactly this version.
- **ROS 2**: a toolbox for robot programs. Each small program is a *node*; nodes send messages to each other on *topics*. "Jazzy" is the version name.
- **Gazebo**: a physics simulator. It is a virtual world where a virtual robot can drive and bump into things. Jazzy pairs with *Gazebo Harmonic*.

## Part 2: Prepare Windows

1. Check virtualization is on: press `Ctrl+Shift+Esc` > **Performance** tab > **CPU**. It should say **Virtualization: Enabled**. If Disabled, see Problem 1.
2. Open the Start menu, type `PowerShell`, right-click **Windows PowerShell**, choose **Run as administrator**, click Yes.
3. Go to the lesson folder. Download this repo's ZIP from GitHub (green **Code** button > **Download ZIP**), unzip it, then in PowerShell (replace `<your sim-lessons folder>` with the folder where you unzipped or cloned this repo, for example `C:\Users\you\projects\sim-lessons`):

```powershell
cd <your sim-lessons folder>\lesson-0
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\setup.ps1
```

The second line only allows scripts in this one window. The script checks you have 30 GB free on C:, checks you are an administrator, then runs `wsl --install -d Ubuntu-24.04`.

Expected output: `[1/3]`, `[2/3]`, `[3/3]`, then `Done. If Windows asks you to restart, RESTART NOW.` followed by two reminder lines (open Ubuntu 24.04 after the restart; next is Part 3). If Ubuntu 24.04 is already installed it says so and does nothing.

**Restart your PC if asked.** You can re-run `setup.ps1` any time; it skips what is done.

## Part 3: First start of Ubuntu

1. Open Start menu > **Ubuntu 24.04**. A black window appears and says it is installing (a minute or two).
2. Type a username (lowercase, no spaces) and press Enter.
3. Type a password and press Enter. **Nothing shows while you type. That is normal.** Repeat it to confirm. Remember it: Linux asks for it when installing.

You are now in Linux. The prompt looks like `thato@PC:~$`.

## Part 4: Install ROS 2 and Gazebo

Copy the script into Ubuntu. In the Ubuntu window:

```bash
cp /mnt/c/Users/<your Windows name>/<your sim-lessons folder>/lesson-0/install_ros2.sh ~/
```

If that says "No such file", check both placeholders. Run `ls /mnt/c/Users` to see your Windows name (it can differ from your Ubuntu one), then `ls /mnt/c/Users/<your Windows name>` to find your sim-lessons folder. Example: `/mnt/c/Users/thato/projects/sim-lessons/lesson-0/install_ros2.sh`.

Then run it:

```bash
bash ~/install_ros2.sh
```

Type your Ubuntu password when asked. The script prints `[1/6]` to `[6/6]`: locale, universe source, ROS apt source, install (the long one, 10 to 30 minutes), rosdep, and adding ROS to `~/.bashrc` (so every new Ubuntu window can use ROS). It is safe to re-run if your internet drops.

Expected last lines: `Done! Close this Ubuntu window and open a new one`.

If you see `\r` or `set: pipefail: invalid option name` errors, your copy has Windows line endings. Fix it with `sed -i 's/\r$//' ~/install_ros2.sh` and run `bash ~/install_ros2.sh` again.

## Part 5: Check that it works

Close the Ubuntu window and open a new one.

**Test A: ROS 2 nodes talking.** Run:

```bash
ros2 run demo_nodes_cpp talker
```

Expected: lines like `Publishing: 'Hello World: 1'`. Leave it running. Open a *second* Ubuntu window (Start > Ubuntu 24.04 again) and run:

```bash
ros2 run demo_nodes_cpp listener
```

Expected: `I heard: [Hello World: 5]` and so on. Your two nodes are talking. Press `Ctrl+C` in both windows.

**Test B: Gazebo.** Run:

```bash
gz sim -v4 shapes.sdf
```

Expected: a Gazebo window opens (through WSLg) showing a box, sphere and cylinder. Click the play button at the bottom left. Close the window when done. The first start can take a minute.

**Test C: ROS and Gazebo together:**

```bash
ros2 launch ros_gz_sim gz_sim.launch.py gz_args:="shapes.sdf"
```

If all three work, Lesson 0 is done.

## Common problems

1. **"Virtualization is disabled" / WSL error 0x80370102.** Restart, press the BIOS key at boot (Del or F2 for most Ryzen boards), find **SVM Mode** (AMD's name for virtualization) and set it Enabled, save and exit.
2. **`wsl --install` does nothing or prints help text.** Your Windows is old. Run Windows Update, then retry.
3. **Gazebo or other windows do not appear.** WSLg provides windows. In PowerShell run `wsl --update`, then `wsl --shutdown`, then reopen Ubuntu. Also test with `sudo apt install -y x11-apps && xeyes`.
4. **Gazebo is slow or black.** Update your NVIDIA driver on Windows (not inside Ubuntu); install the normal GeForce driver from nvidia.com or GeForce Experience. Check with `nvidia-smi` in Ubuntu. A GTX 1660 SUPER handles simple scenes fine. If rendering is broken, try software rendering: `LIBGL_ALWAYS_SOFTWARE=1 gz sim shapes.sdf`.
5. **Not enough disk space.** `setup.ps1` stops below 30 GB. WSL lives on C: by default.
6. **`ros2: command not found`.** Open a new Ubuntu window, or run `source /opt/ros/jazzy/setup.bash`.
7. **Download errors in the install script.** Just run it again.
8. **`setup.ps1` stops at `[3/3]`.** Install Ubuntu by hand. Open Start, type `PowerShell`, right-click **Windows PowerShell**, choose **Run as administrator**, then run `wsl --install -d Ubuntu-24.04`. If Windows asks you to reboot, do it. Then open PowerShell as administrator again and re-run `.\setup.ps1` (it skips what is done).

## Quiz

Why do we install ROS inside WSL instead of directly on Windows?

## Try it yourself

Change the `shapes.sdf` command to open `empty.sdf`. What do you see?
