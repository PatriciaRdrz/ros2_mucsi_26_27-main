# Práctica 2: cámara, calibración y procesado de imágenes con ROS 2 Jazzy

Paquete ROS 2 que ingiere imágenes de una cámara mediante `usb_cam`, almacena 10
imágenes distintas, calibra la cámara con `camera_calibration` y aplica la
calibración con OpenCV con `cv_bridge`.

**Grupo:** Patricia Rodríguez y Giovanna Lani
**Asignatura:** Robótica y Automatización Inteligente

## Contenido

| Elemento | Descripción |
|---|---|
| `launch/camara.launch.py` | Lanza `usb_cam`, que publica las imágenes en `/usb_cam/image_raw` |
| `launch/practica2.launch.py` | Lanza la cámara y el corrector a la vez |
| `practica2/suscriptor_imagenes.py` | Ingiere y guarda 10 imágenes distintas |
| `practica2/corrector.py` | Aplica la calibración y publica `/usb_cam/image_corregida` |
| `practica2/visor_camara.py` | Muestra original y corregida lado a lado |
| `practica2/constantes.py` | Topics, carpetas y constantes compartidas |
| `config/camara.yaml` | Resultado de la calibración (matriz K y distorsión D) |

## 1. Preparar la cámara en Windows (Docker Desktop + WSL 2)

El contenedor no ve la webcam por defecto. Hay que pasarla de Windows a WSL con `usbipd` y declararla en `docker-compose.yml`.

### 1.1 Instalación (solo la primera vez)

PowerShell **como administrador**:

```powershell
wsl --update
winget install usbipd
```

Cierra PowerShell y ábrelo de nuevo como administrador. Después, con la cámara enchufada:

```powershell
usbipd list
```

Anota el `BUSID` de tu cámara (por ejemplo `1-2`) y compártela:

```powershell
usbipd bind --busid 1-2
```

### 1.2 Dispositivo en `docker-compose.yml`

En el servicio `desktop`:

```yaml
    devices:
      - /dev/video0:/dev/video0
      - /dev/video1:/dev/video1
    group_add:
      - video
```

### 1.3 Imagen con `camera_calibration`

Añade `ros-jazzy-camera-calibration` (y `ros-jazzy-usb-cam` si no está) a la lista de
paquetes `apt` de `dockerfiles/Dockerfile_novnc` y reconstruye:

```powershell
docker build -f dockerfiles/Dockerfile_novnc -t mucsi_26_27_desktop_novnc .
```

Sin reconstruir, puede instalarse dentro del contenedor con `sudo apt install -y ros-jazzy-camera-calibration`, pero se pierde si se recrea.

### 1.4 Cada sesión de trabajo

1. Abrir Docker Desktop y esperar a `Engine running`.
2. PowerShell **admin**: conectar la cámara a WSL.
   ```powershell
   usbipd attach --wsl --busid 1-2
   wsl -d docker-desktop ls /dev/video*
   ```
   Deben aparecer `/dev/video0` y `/dev/video1`.
3. PowerShell normal, en la carpeta del repositorio:
   ```powershell
   docker compose up -d desktop
   ```
4. Abrir http://localhost:6081 (contraseña `laboratorio`).

La cámara debe estar conectada a WSL antes de arrancar el contenedor. Hay que repetir el `attach` tras reiniciar el PC.

### 1.5 Comprobación

Dentro del contenedor:

```bash
ls -l /dev/video*
ros2 pkg list | grep -E "usb_cam|camera_calibration"
```

## 2. Compilación

Dentro del contenedor:

```bash
cd ~/ros_workspace
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select practica2
source install/setup.bash
```

## 3. Ejecución

### 3.1 Publicar la cámara (requisito 1)

```bash
ros2 launch practica2 camara.launch.py
ros2 topic hz /usb_cam/image_raw        # otra terminal: comprobar la frecuencia
```

Parámetros de la cámara (dispositivo, resolución, formato) en las constantes de `camara.launch.py`. Se usa `mjpeg2rgb` a 640x480.

### 3.2 Ingerir 10 imágenes distintas (requisito 2)

```bash
ros2 run practica2 suscriptor_imagenes
```

Mueve la cámara o el objeto entre capturas. Las imágenes quedan en `ros_workspace/resultados_practica2/imagenes/imagen_01.png ... imagen_10.png`.

### 3.3 Calibrar la cámara (requisito 3)

Con la cámara publicando y desde el escritorio noVNC:

```bash
ros2 run camera_calibration cameracalibrator --size 9x6 --square 0.025 --no-service-check --ros-args -r image:=/usb_cam/image_raw
```

- `--size`: **esquinas interiores** del tablero (columnas x filas). [9x6]
- `--square`: lado de una casilla en metros. [0.025]
- `--no-service-check`: `usb_cam` no ofrece el servicio que el calibrador espera.

Procedimiento: mover el tablero por toda la imagen (centro, esquinas), cerca y lejos, e inclinado, hasta que las barras X, Y, Size y Skew se pongan en verde. Entonces pulsar **CALIBRATE** (esperar unos segundos) y **SAVE**. Se crea `/tmp/calibrationdata.tar.gz`. Copiar el resultado al paquete:

```bash
mkdir -p /tmp/cal && tar -xzf /tmp/calibrationdata.tar.gz -C /tmp/cal
cp /tmp/cal/ost.yaml ~/ros_workspace/src/practica2/config/camara.yaml
```

Después, recompilar para instalar el YAML (`colcon build ...` y `source`).

Resultado de mi calibración (resolución 640x480):

| Parámetro | Valor |
|---|---|
| Error de reproyección | [ ... px] |
| Matriz de cámara K | [fx, fy, cx, cy] |
| Distorsión D | [k1, k2, p1, p2, k3] |

### 3.4 Aplicar la calibración (requisito 4)

```bash
ros2 run practica2 corrector
```

Publica `/usb_cam/image_corregida` y guarda `resultados_practica2/comparacion.png`
(original y corregida juntas). Para verlo en vivo:

```bash
ros2 run practica2 visor_camara
```

También se puede lanzar cámara y corrector con un solo comando:

```bash
ros2 launch practica2 practica2.launch.py
```