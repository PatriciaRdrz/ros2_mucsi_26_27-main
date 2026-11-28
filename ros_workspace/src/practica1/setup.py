from setuptools import find_packages, setup

package_name = 'practica1'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='laboratorio',
    maintainer_email='patricia.r@opendeusto.es',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'suscriptor = practica1.suscriptor:main',
            'movimiento = practica1.movimiento:main',
            'graficas = practica1.graficas:main',
        ],
    },
)
