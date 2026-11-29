#!/usr/bin/env python3

#
## challenge_node.py
#
#  Based off of turtle-and-crane from the 2026 summer introduciton project; Repurposed as the "main" control node for the bot.
#

import rclpy
from rclpy.node import Node
import time
from sensor_msgs.msg import Joy

from .robot import Robot


class ChallengeNode(Node):

    def __init__(self):
        super().__init__("cmd_vel_listener")
        self.subscription = self.create_subscription(
            Joy,
            'cmd_vel',
            self.listener_callback,
            10
        )

        self.robot = Robot(self)

        self.get_logger().info("All systems: Nominal.")

        self.deg_change = 15 # increase for more rotation; Default: 15

        # i*self.deg_change for i in range(0, int(360/self.deg_change))
        self.possible_rotations = [i*self.deg_change for i in range(0, int(360/self.deg_change))]

        self.base_rotation = 0

        self.curr_pose = [0, 0, 0, 0, 0]

        self.axes_tolerance = 0.5  # change to make the sticks more sensitive

        self.hold_duration_sec = 0.5  # change to make changes to arm positions faster
        
        self.press_start_time = None
        self.repeat_while_held = True
        self.has_triggered = False

    def listener_callback(self, msg: Joy):
        # oh how i miss switch statements
        now = self.get_clock().now()

        # base movement
        if msg.axes[1] > self.axes_tolerance:
            self.robot.base.hold_forward()
        if msg.axes[1] < -self.axes_tolerance:
            self.robot.base.hold_backward()
        if msg.axes[0] > self.axes_tolerance:
            self.robot.base.hold_left()
        if msg.axes[0] < -self.axes_tolerance:
            self.robot.base.hold_right()

        # arm movement
        # FIXME: holy spaghetti batman
        if msg.axes[3] > self.axes_tolerance:
            if self.press_start_time is None:
                self.press_start_time = now
                self.has_triggered = False
            else:
                elapsed_sec = (now - self.press_start_time).nanoseconds / 1e9
                
                if elapsed_sec >= self.hold_duration_sec and not self.has_triggered:
                    if self.base_rotation < max(self.possible_rotations):
                        self.base_rotation += self.deg_change
                    
                    if self.repeat_while_held:
                        # Reset timer to trigger again after another hold_duration_sec
                        self.press_start_time = now 
                    else:
                        # Lock until button is released
                        self.has_triggered = True
                    self.get_logger().info(f'Threshold met! Counter: {self.base_rotation}')
 
                    self.curr_pose[0] = self.base_rotation
                    print(self.curr_pose)

                    self.robot.arm.move(self.curr_pose)

        elif msg.axes[3] < -self.axes_tolerance:
            if self.press_start_time is None:
                self.press_start_time = now
                self.has_triggered = False
            else:
                elapsed_sec = (now - self.press_start_time).nanoseconds / 1e9
                
                if elapsed_sec >= self.hold_duration_sec and not self.has_triggered:
                    if -max(self.possible_rotations) < self.base_rotation:
                        self.base_rotation -= self.deg_change
                    
                    if self.repeat_while_held:
                        # Reset timer to trigger again after another hold_duration_sec
                        self.press_start_time = now 
                    else:
                        # Lock until button is released
                        self.has_triggered = True
                    self.get_logger().info(f'Threshold met! Counter: {self.base_rotation}')

                    self.curr_pose[0] = self.base_rotation
                    print(self.curr_pose)

                    self.robot.arm.move(self.curr_pose)
        else:
            self.press_start_time = None
            self.has_triggered = False

        # hand
        # six seveeeeen
        if msg.buttons[0]:
            self.robot.arm.move([0, 0, 0, 0, 0])


       




def main(args=None):

    rclpy.init(args=args)

    node = ChallengeNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()