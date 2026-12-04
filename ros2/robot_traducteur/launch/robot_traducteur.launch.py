from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(package='robot_traducteur', executable='traducteur', name='traducteur', output='screen'),
        Node(package='robot_traducteur', executable='voix', name='voix', output='screen'),
    ])
