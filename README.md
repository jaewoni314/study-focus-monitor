# 공부 집중 모니터링 시스템

> 라즈베리파이와 YOLO로 **공부에 집중하고 있는지**를 실시간으로 판단하고, LED와 소리, 웹 대시보드로 알려주는 시스템입니다.

**2025-2학기 모바일 & 스마트시스템 미니 프로젝트**로 진행했습니다.

<p>
  <img alt="Raspberry Pi 4B" src="https://img.shields.io/badge/Raspberry%20Pi-4B-A22846?logo=raspberrypi&logoColor=white"/>
  <img alt="Python" src="https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white"/>
  <img alt="OpenCV YOLOv4-tiny" src="https://img.shields.io/badge/OpenCV-YOLOv4--tiny-5C3EE8?logo=opencv&logoColor=white"/>
  <img alt="Flask" src="https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white"/>
  <img alt="MQTT" src="https://img.shields.io/badge/MQTT-660066?logo=mqtt&logoColor=white"/>
</p>

## 시연 영상

<p align="center">
  <a href="docs/demo/demo.mp4"><img alt="시연 영상 미리보기" src="docs/demo/preview.gif" width="640"/></a>
</p>

<p align="center"><a href="docs/demo/demo.mp4">시연 영상 보기 (MP4, 4분 15초)</a></p>

앞부분은 프로젝트 소개, 뒷부분은 대시보드 시연입니다. 시연은 자리 비움 → 휴식 → 책 공부 → 노트북 공부 → 거리 경고 → 스마트폰 사용 → 다시 집중 순서이며, 위 GIF는 이 부분을 8배속으로 보여줍니다.

> **영상 속 인물 안내**: 원래 시연 영상에는 제가 직접 등장합니다. 공개 저장소에 올리면서 개인정보 보호를 위해 카메라 장면을 [Pexels](https://www.pexels.com/license/)의 무료 라이선스 영상으로 바꿨습니다. 아래 스크린샷도 같은 영상을 사용했습니다.

<details>
<summary>시연 영상 제작 방식과 출처</summary>

<br>

- 컴퓨터에서 `main.py`의 판단 로직과 YOLOv4-tiny 감지를 그대로 실행하며 녹화했습니다. 화면의 감지 상자는 실제 감지 결과입니다.
- 거리와 온습도는 예시 값입니다.
- LED와 스피커는 실제 기기를 촬영한 장면입니다. 첫 거리 경고음은 실제 녹음이고, 나머지 알림음은 같은 주파수의 소리를 편집 때 넣었습니다.
- 책, 스마트폰 장면: Polina Tankilevitch, Pexels ([책](https://www.pexels.com/video/a-young-man-reading-a-book-indoors-8550158/), [스마트폰](https://www.pexels.com/video/a-young-man-using-his-cellphone-while-studying-8550155/)). 휴식과 자리 비움 장면은 책 영상의 일부를 잘라 썼습니다.
- 노트북 장면: [Pexels](https://www.pexels.com/video/young-man-looking-at-clipboard-and-using-laptop-6930823/)

</details>

## 상태 판단

카메라에 잡힌 물체와 초음파 센서의 거리를 합쳐 네 가지 상태로 나눕니다.

| 상태 | 조건 | LED (빨강 / 노랑) | 소리 |
| --- | --- | --- | --- |
| **집중** | 사람 + 책 또는 노트북 | 꺼짐 / 꺼짐 | 집중 시작음 600Hz |
| **휴식** | 사람만 감지 | 켜짐 / 꺼짐 | |
| **방해** | 사람 + 스마트폰 5초 이상 | 0.5초 간격으로 함께 깜빡임 | 경고음 800Hz |
| **자리 비움** | 사람이 없거나 거리 100cm 초과 | 켜짐 / 켜짐 | |

- **거리**: 30~50cm가 적정입니다. 벗어난 채로 3초가 지나면 1000Hz 경고음이 울리고, 다음 경고까지 10초를 쉽니다.
- **온습도**: 20~23°C, 40~60%를 벗어나면 대시보드에 경고로 표시합니다.
- **감지 유지**: 책, 노트북, 스마트폰은 마지막으로 보인 뒤 3초 동안 감지된 것으로 처리해 상태가 흔들리지 않게 했습니다.

## 웹 대시보드

상단 전체가 상태 색으로 바뀌어 멀리서도 지금 상태를 알아볼 수 있습니다.

<p>
  <img alt="집중 상태 화면" src="docs/images/status-focused.png" width="49%"/>
  <img alt="휴식 상태 화면" src="docs/images/status-rest.png" width="49%"/>
  <img alt="스마트폰 사용 상태 화면" src="docs/images/status-distracted.png" width="49%"/>
  <img alt="자리 비움 상태 화면" src="docs/images/status-absent.png" width="49%"/>
</p>

- **막대**: 거리, 온도, 습도의 현재 값과 적정 범위를 함께 보여주고, 벗어나면 빨간 글씨로 알려줍니다.
- **그래프**: 최근 20개의 온도와 습도를 적정 범위 띠와 함께 그립니다.
- **연결 끊김**: 서버가 응답하지 않으면 상태 아래에 안내가 나옵니다.

> 프로젝트를 마친 뒤 대시보드 디자인을 새로 만들었습니다. 화면의 거리와 온습도는 예시 값입니다.

| 책 감지 | 노트북 감지 | 스마트폰 감지 |
| --- | --- | --- |
| <img alt="책 감지" src="docs/images/detect-book.jpg"/> | <img alt="노트북 감지" src="docs/images/detect-laptop.jpg"/> | <img alt="스마트폰 감지" src="docs/images/detect-phone.jpg"/> |

## 시스템 구성

<p align="center"><img alt="시스템 구성도" src="docs/images/architecture.png" width="700"/></p>

| 부품 | 연결 | 역할 |
| --- | --- | --- |
| Raspberry Pi 4B | | YOLO 추론, 센서 제어, 웹 서버 |
| USB 웹캠 | USB | 320x240 영상 입력 |
| 초음파 센서 HC-SR04 | TRIG GPIO 20, ECHO GPIO 16 | 사용자와의 거리 측정 |
| 온습도 센서 HTU21D | SDA GPIO 2, SCL GPIO 3 | 온도와 습도 측정 |
| LED 빨강, 노랑 | GPIO 5, GPIO 6 | 상태 표시 |
| USB 스피커 | USB | 알림음 |

<p align="center"><img alt="회로 사진" src="docs/images/circuit.png" width="360"/></p>

## 프로젝트 구조

```
study-focus-monitor/
├── main.py              # 상태 판단, LED 제어, 시간 누적을 맡는 메인 루프
├── yolo_detect.py       # 카메라 입력과 YOLOv4-tiny 객체 감지
├── hardware.py          # 초음파, 온습도 센서와 LED
├── audio_manager.py     # sox 로 알림음 생성, aplay 로 재생
├── mqtt_client.py       # study/status 토픽으로 상태 발행
├── web_server.py        # Flask 대시보드, 상태 API, 영상 스트리밍
├── templates/index.html
├── static/css/style.css
├── static/js/app.js     # 1초마다 상태를 받아 화면과 차트 갱신
├── download_model.sh    # YOLO 모델 파일 내려받기
└── docs/                # 시연 영상과 이미지
```

| 주소 | 내용 |
| --- | --- |
| `/` | 웹 대시보드 |
| `/api/status` | 현재 상태, 센서 값, 통계 (JSON) |
| `/video_feed` | 감지 결과를 그린 실시간 영상 (MJPEG) |

## 실행 방법

라즈베리파이에서 I2C를 켠 뒤 실행합니다.

```bash
sudo apt install sox alsa-utils mosquitto
python3 -m venv myenv && source myenv/bin/activate
pip install -r requirements.txt
./download_model.sh
python main.py
```

브라우저에서 `http://<라즈베리파이 IP>:8080`으로 접속합니다. MQTT 브로커가 없어도 나머지 기능은 동작합니다.

## 알려진 제한

- 집중 시간과 자리 비움 시간은 해당 상태가 다시 시작되면 0초부터 셉니다. 하루 누적 시간은 저장하지 않습니다.
- 센서를 읽지 못하면 온도 22.0°C, 습도 50.0%를 대신 표시합니다.
- 계획했던 태블릿 필기 인식은 정확도와 성능 문제로 제외했습니다.
