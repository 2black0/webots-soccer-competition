import math
from rcj_soccer_robot import RCJSoccerRobot, TIME_STEP

class MyRobot1(RCJSoccerRobot):
    def run(self):
        while self.robot.step(TIME_STEP) != -1:
            if self.is_new_data():
                data = self.get_new_data()
                
                # Check for new ball data
                if self.is_new_ball_data():
                    ball_data = self.get_new_ball_data()
                    ball_vector = ball_data["direction"]
                    
                    # Determine steering direction (0 = forward, -1 = turn right, 1 = turn left)
                    if -0.13 <= ball_vector[1] <= 0.13:
                        direction = 0
                    else:
                        direction = -1 if ball_vector[1] < 0 else 1
                    
                    # If the ball is in front, run forward; otherwise, turn towards it
                    if direction == 0:
                        left_speed = 10
                        right_speed = 10
                    else:
                        left_speed = direction * 6
                        right_speed = direction * -6
                else:
                    # If ball is not visible, spin to search for it
                    left_speed = 6
                    right_speed = -6
                    
                # Set speed to motors
                self.left_motor.setVelocity(left_speed)
                self.right_motor.setVelocity(right_speed)
