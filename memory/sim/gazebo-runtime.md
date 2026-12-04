# Gazebo: ambiente de execução e armadilhas

**Escopo:** `robocar/sim/**`, `robocar/src/robocar/bridge/gazebo.py`, `robocar/src/robocar/camera/gazebo.py`, `robocar/src/robocar/gazebo_harness.py`, `robocar/src/robocar/gazebo_truth.py`, `robocar/tools/run_gazebo_mission.sh`, `robocar/tests/test_gazebo_*.py`.

- Rodar com o ROS carregado, a partir de `robocar/`: `source /opt/ros/jazzy/setup.bash` e `PYTHONPATH=src:$PYTHONPATH .venv/bin/python -m robocar --mode gazebo`. Só `PYTHONPATH=src` perde o `rclpy`.
- Pytest com o ROS carregado exige `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`. Sem isso, o plugin `launch_testing` falha por falta de `lark` no `.venv`. A suíte normal, sem ROS, não precisa da variável.
- Um `gz sim` órfão continua respondendo nos mesmos tópicos, com modelos antigos (placas pretas, imagens erradas). Mate o grupo de processos inteiro, não só o `ros2 launch`. O roteiro já faz isso e imprime `leftover_processes`.
- `gz sdf -k` no mundo precisa de `SDF_PATH` apontando para `sim/trekking_gazebo/models`. O roteiro já exporta essa variável.
- Rodas com colisão cilíndrica dão curvas cerca de 4% mais abertas. Esferas do mesmo raio corrigem (0,01%). Não volte para cilindro.
- O plugin `AckermannSteering` lê `angular.z` como taxa de guinada, não como ângulo de esterço: `ω = v·tan(δ)/L`.
- O spawn em x = 3,4258775 alinha o eixo traseiro, origem da odometria, com a pose do mundo. Com x = 3,50, a odometria fica deslocada em L/2 = 0,074 m.
- `ros2 topic echo` iniciado antes de o tópico existir grava só o aviso. Espere o tópico aparecer antes de gravar.
- Os gravadores de diagnóstico e os callbacks em Python baixam o fator de tempo real para cerca de 0,7. O Gazebo sozinho marca 1,0. Use o `/clock` como referência, não o relógio do sistema.
