# FIchier pour montrer comment lancer le nœud ROS2 « traducteur » pour écouter les phrases en français et publier la traduction. Il réutilise exactement la même chaîne IA que le tableau de bord.
import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'robot_traducteur'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Ramatoulaye Diawane',
    maintainer_email='rdiawane2001@gmail.com',
    description='Nœuds ROS 2 du robot traducteur multilingue',
    license='TODO',
    entry_points={
        'console_scripts': [
            'traducteur = robot_traducteur.noeud_traducteur:main',
            'voix = robot_traducteur.noeud_voix:main',
        ],
    },
)
