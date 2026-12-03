import cv2
import numpy as np

from robocar.traffic_light import (
    FAIXAS_HSV,
    FRAMES_AMARELO,
    FRAMES_VERDE,
    FRAMES_VERMELHO,
    ControleLargada,
    detectar_regioes,
)

FRAME_SIZE_HW = (480, 640)
LAMP_RADIUS_PX = 20
LAMP_CENTER_X_PX = 320
LAMP_Y_PX = {"VERMELHO": 100, "AMARELO": 160, "VERDE": 220}
LAMP_BGR = {"VERMELHO": (0, 0, 255), "AMARELO": (0, 255, 255), "VERDE": (0, 255, 0)}


def lamp_detections(color):
    frame = np.zeros((*FRAME_SIZE_HW, 3), dtype=np.uint8)
    cv2.circle(frame, (LAMP_CENTER_X_PX, LAMP_Y_PX[color]), LAMP_RADIUS_PX, LAMP_BGR[color], -1)
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    return {name: detectar_regioes(hsv, name) for name in FAIXAS_HSV}


def feed(controle, color, frames):
    detections = lamp_detections(color)
    for _ in range(frames):
        controle.atualizar(detections)


def test_synthetic_lamp_is_detected_in_its_own_color_only():
    detections = lamp_detections("VERDE")
    assert len(detections["VERDE"]) == 1
    assert detections["VERMELHO"] == [] and detections["AMARELO"] == []


def test_full_sequence_authorizes_only_after_required_green_frames():
    controle = ControleLargada()
    feed(controle, "VERMELHO", FRAMES_VERMELHO)
    feed(controle, "AMARELO", FRAMES_AMARELO)
    feed(controle, "VERDE", FRAMES_VERDE - 1)
    assert not controle.largada_autorizada
    feed(controle, "VERDE", 1)
    assert controle.largada_autorizada


def test_green_alone_never_authorizes():
    controle = ControleLargada()
    feed(controle, "VERDE", 3 * FRAMES_VERDE)
    assert not controle.largada_autorizada


def test_green_without_yellow_after_red_does_not_authorize():
    controle = ControleLargada()
    feed(controle, "VERMELHO", FRAMES_VERMELHO)
    feed(controle, "VERDE", 3 * FRAMES_VERDE)
    assert not controle.largada_autorizada
