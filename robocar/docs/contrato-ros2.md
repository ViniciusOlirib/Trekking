# Contrato ROS 2 do carro

O que a `hardware_interface` precisa cumprir para a missão (`python -m robocar --mode ros2`) mover o carro. A missão publica `/cmd_vel` e lê `/odom`. Nada mais.

## 1. Tópicos

| Tópico | Tipo | Sentido | Taxa | QoS |
|---|---|---|---|---|
| `/cmd_vel` | `geometry_msgs/Twist` (padrão) ou `TwistStamped` | missão publica | 50 Hz | reliable, profundidade 10 |
| `/odom` | `nav_msgs/Odometry` | `hardware_interface` publica | 50 Hz (mínimo 20 Hz) | reliable ou best effort |

- Os nomes e o tipo do `/cmd_vel` vêm de `config/ros2.json` (`cmd_vel_topic`, `cmd_vel_type`, `odom_topic`). `cmd_vel_type` é `"twist"` ou `"twist_stamped"`.
- `TwistStamped` leva `header.stamp` com a hora atual e `header.frame_id` `base_link`.
- A missão usa só `linear.x` e `angular.z` do `/cmd_vel`. Os outros campos ficam em zero.
- A missão usa só `header.stamp`, `pose.pose.position.x`, `pose.pose.position.y` e `pose.pose.orientation` do `/odom`. Ignora as covariâncias, o `twist`, o `frame_id` e o `child_frame_id`.

## 2. Comando

REP-103: `x` para a frente, `y` para a esquerda, `z` para cima, rotação positiva no sentido anti-horário.

```text
linear.x  = v                  [m/s, + para a frente]
angular.z = v · tan(δ) / L     [rad/s, + para a esquerda]
```

- `δ` é o esterço do eixo dianteiro e `L` = 0,148245 m é a distância entre eixos.
- Para recuperar o esterço: `δ = atan(angular.z · L / v)`, com `v ≠ 0`.
- Com `v = 0`, `angular.z = 0`.

Limites do carro (`config/vehicle.json`):

| Grandeza | Valor |
|---|---|
| Velocidade | 0,715 m/s |
| Esterço máximo | 0,5236 rad |
| Velocidade angular da roda | 21,99 rad/s |
| Ticks do encoder por volta da roda | 937 |
| Raio da roda | 0,0325 m |

A missão cruza a 0,45 m/s e nunca publica acima de 0,715 m/s.

## 3. Odometria

- A pose é a do **centro do eixo traseiro**, não a do centro do carro.
- A origem do frame `odom` é livre: a missão ancora a primeira leitura na largada, com rotação e translação.
- O yaw sai do quaternion, anti-horário.
- `header.stamp` avança a cada mensagem.
- O carro parado continua publicando a 50 Hz, com a mesma pose e o `header.stamp` novo.

## 4. Tempos e segurança

- A missão entra em `FAILSAFE`, publica zero e para se o `/odom` ficar 0,25 s sem mensagem nova ou com o `header.stamp` parado, ou se a pose não for finita.
- Pose igual não é falha. A missão olha só a chegada e o `header.stamp`, nunca a mudança de pose.
- **Watchdog da `hardware_interface`:** sem `/cmd_vel` por 0,25 s, ela zera os motores. A missão publica a 50 Hz.
- No fim da prova, no fail-safe, no `SIGINT` e no `SIGTERM`, a missão publica velocidade zero antes de sair.

## 5. Testar sem a missão

Com a `hardware_interface` no ar e o ROS carregado:

```bash
source /opt/ros/jazzy/setup.bash
ros2 topic hz /odom
ros2 topic echo /odom --once
ros2 topic pub -r 50 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2}, angular: {z: 0.0}}"
```

- A taxa do `/odom` fica em 50 Hz com o carro parado e andando.
- O carro anda para a frente a 0,2 m/s, e o `x` do `/odom` cresce.
- Ao interromper o `ros2 topic pub`, os motores param em até 0,25 s.

Para validar a configuração da missão sem acionar nada:

```bash
PYTHONPATH=src:$PYTHONPATH .venv/bin/python -m robocar --mode ros2 --check-config
```

## 6. O que a equipe confirma na entrega

- O tipo do `/cmd_vel` (`Twist` ou `TwistStamped`).
- A pose do `/odom` no centro do eixo traseiro.
- O `/odom` a 50 Hz, também com o carro parado.
- O watchdog de 0,25 s do `/cmd_vel`.

## 7. No Gazebo

- Quem publica o `nav_msgs/Odometry` é o nó de encoders, `tools/encoder_odom_node.py`, em `/wheel_odom` (`odom_topic` de `config/gazebo.json`). Ele faz o papel da `hardware_interface`: lê as juntas das rodas traseiras de `/joint_states`, converte em ticks e integra a pose do eixo traseiro com a mesma conta da `WheelOdometry`, que usa a bitola efetiva `odom_track_width_m` (`config/vehicle_sim.json`, calibrada por `tools/calibrate_odom_track.sh`) no rumo. O `header.stamp` é o do `/joint_states`, em tempo simulado.
- O `/odom` do plugin `AckermannSteering` continua no ar só como diagnóstico. Ele é cinemático e não vê o escorregamento em curva fechada (`corner_turn_radius_m` de 0,28 m), então o yaw dele se afasta do carro real.
- `tools/run_gazebo_mission.sh` sobe e encerra o nó.
