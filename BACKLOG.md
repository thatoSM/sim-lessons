# Backlog

Things that are not built because they cost money, need hardware, or need your decision first.

## SmolVLA on the Lesson 4 robot (Lesson 13)

**Why not built:** not about money. The weights are free; the blockers are listed below. Nothing here was run: Hugging Face is not reachable from the cloud where the lessons are written.

| Step | Cost | What it needs from you |
|---|---|---|
| Download `lerobot/smolvla_base` | free, about 1 to 2 GB (not verified), disk on `C:` | your OK (over the 500 MB rule); keep it in one folder you can delete |
| Install LeRobot with the `smolvla` extra | free, probably a few GB of Python packages (PyTorch) | your OK for the size; use a venv you can delete |
| Record 50+ demonstration episodes in Gazebo (camera frames + speed/turn commands) | free, a few hours of your time | a small recorder node (a Lesson 14-style ROS 2 job) |
| Fine-tune on those demos | free only on a Colab free GPU (limited and not guaranteed) or your GTX 1660 SUPER (unmeasured VRAM and heat, hours) | the Lesson 12 temperature and time caps, and your go-ahead |
| Run it as a ROS 2 node with a clamp between it and `/cmd_vel` | free | `vla_toy.py` shows the clamp and the chunk queue |

**What it would add:** a controller that follows spoken instructions by *looking*, with no map and no waypoint list. **What it would not add:** safety (needs the clamp and the allow-list), or accuracy on a small amount of data (expect it to be worse than the PID on any task the PID can do).

**Recommendation:** do not build it for the capstone. Lesson 10's allow-list design is safer and already works.
