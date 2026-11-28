# Práctica 1: extracción de datos de un robot UR3e con ROS 2 Jazzy

Paquete ROS 2 que registra la **posición, velocidad y aceleración** de las articulaciones de un UR3e simulado mientras ejecuta tres trayectorias (joint, lineal y circular).

**Grupo:** Patricia Rodríguez y Giovanna Lani

**Asignatura:** Robótica y Automatización Inteligente

## Contenido

| Paquete | Tipo | Descripción |
|---|---|---|
| `practica1` | `ament_python` | Nodos `suscriptor` y `movimiento` |
| `practica1_msgs` | `ament_cmake` | Mensaje personalizado `DatosArticulaciones` |

Archivos principales de `practica1/practica1/`:

- `control_robot.py`: clase `ControlRobot` de la carpeta ejemplos, sin modificar.
- `movimiento.py`: ejecuta las tres trayectorias y avisa al suscriptor.
- `suscriptor.py`: lee `/joint_states`, calcula posición, velocidad y aceleración, y guarda un CSV por trayectoria.

## Compilación

Dentro del contenedor (`lab.bat terminal` o `./lab.sh terminal`):

```bash
cd /home/laboratorio/ros_workspace
colcon build --symlink-install --packages-select practica1_msgs
source install/setup.bash
colcon build --symlink-install --packages-select practica1
source install/setup.bash
```

## Ejecución

Se necesitan tres terminales. Las dos últimas son del contenedor, con `source`.

**Terminal 1: simulación** (en el host)

```bash
lab.bat sim 203        # Windows
./lab.sh sim 203       # Linux / macOS
```

El escritorio con RViz está en http://localhost:6081 (contraseña `laboratorio`).

**Terminal 2: suscriptor** (dejar escuchando)

```bash
ros2 run practica1 suscriptor
```

**Terminal 3: movimiento**

```bash
ros2 run practica1 movimiento
```

El robot hace: HOME, joint, HOME, lineal, HOME, circular, HOME.
Si `movimiento` se queda en "Esperando a que el suscriptor se conecte...", arranca antes el suscriptor.

### Ver el mensaje personalizado (opcional)

En otra terminal del contenedor, mientras se mueve el robot:

```bash
ros2 topic echo /datos_articulaciones
```

### Generar gráficas

En una terminal del contenedor, despues de generar los csv:

```bash
ros2 run practica1 graficas
```

## Resultados

Se generan en `ros_workspace/resultados_practica1/`:

| Archivo | Contenido |
|---|---|
| `joint.csv` | Trayectoria en espacio articular |
| `lineal.csv` | Recta de 10 cm en X |
| `circular.csv` | Círculo de 5 cm de radio en el plano XY |

Columnas: `tiempo`, `tiempo_rel`, y para cada una de las 6 articulaciones
`<articulacion>_pos` (rad), `<articulacion>_vel` (rad/s) y `<articulacion>_acc` (rad/s²).

## Arquitectura

- **`/joint_states`** (`sensor_msgs/JointState`): estado de las articulaciones, a unos 500 Hz.
- **`/trayectoria`** (`std_msgs/String`): `movimiento` publica el nombre de la trayectoria que empieza y `"parar"` cuando termina, así el suscriptor sabe qué grabar y cuándo.
- **`/datos_articulaciones`** (`practica1_msgs/DatosArticulaciones`): cada muestra calculada,con tiempo, trayectoria, nombres, posición, velocidad y aceleración en un solo mensaje.

## Decisiones de diseño

**Aceleración.** `JointState` no incluye aceleración, así que se calcula derivando la velocidad entre dos mensajes consecutivos: `a = (v - v_anterior) / dt`.

**Tiempo.** Se usa la marca de tiempo del mensaje (`header.stamp`), es decir, el tiempo de simulación.

**Trayectorias.**
- *Joint*: `mover_articulaciones`, MoveIt elige el camino en el espacio articular.
- *Lineal*: `mover_trayectoria` con una pose destino (`compute_cartesian_path`), la punta del robot sigue una recta.
- *Circular*: ROS no soporta círculos nativos, el círculo se aproxima uniendo 36 puntos con líneas rectas en el plano XY.

Entre trayectorias el robot vuelve a HOME **sin grabar**, para que las tres partan del mismo punto.

**Ingesta inteligente (reto).** Solo se guardan muestras cuando `max(|velocidad|) > 1e-3 rad/s`, de modo que los periodos en los que el robot está parado se ignoran. Se controla con `SOLO_MOVIMIENTO` en `suscriptor.py`.

**Mensaje personalizado (reto).** `DatosArticulaciones` empaqueta posición, velocidad y aceleración, que `JointState` no ofrece juntas.
