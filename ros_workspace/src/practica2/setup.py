import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'practica2'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), 
        glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='laboratorio',
    maintainer_email='patricia.r@opendeusto.es',
    description='TODO: Package description',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'suscriptor_imagenes = practica2.suscriptor_imagenes:main',
            'corrector = practica2.corrector:main',
            'visor_camara = practica2.visor_camara:main',
        ],
    },
)
