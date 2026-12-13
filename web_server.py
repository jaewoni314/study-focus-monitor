from flask import Flask, render_template, Response, jsonify  # Flask 웹 프레임워크와 필요한 함수들 임포트
import cv2  # OpenCV 라이브러리 (이미지 처리용)
import time  # 시간 지연 함수 사용을 위한 라이브러리
import os  # 파일 경로 작업을 위한 라이브러리


# static 폴더 경로 명시
app = Flask(__name__,  # Flask 애플리케이션 객체 생성 (__name__: 현재 모듈 이름)
            static_folder='static',  # 정적 파일(CSS, JS, 이미지) 폴더 경로 설정
            static_url_path='/static',  # 정적 파일 접근 URL 경로 설정
            template_folder='templates')  # HTML 템플릿 폴더 경로 설정


app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0  # 브라우저 캐시 비활성화 (항상 최신 파일 전송)
app.config["TEMPLATES_AUTO_RELOAD"] = True  # 템플릿 파일 자동 리로드 활성화 (개발 시 편리)


current_state = {  # 현재 시스템 상태를 저장하는 전역 딕셔너리
    "status": "absent",  # 현재 상태 (absent: 자리 비움)
    "message": "시스템 대기 중",  # 상태 메시지
    "distance": 0,  # 거리 값 (cm)
    "distance_status": "측정 중",  # 거리 상태 메시지
    "distance_good": True,  # 거리 적정 여부
    "temperature": 0,  # 온도 값 (°C)
    "humidity": 0,  # 습도 값 (%)
    "focus_time": 0,  # 집중 시간 (초)
    "absent_time": 0,  # 자리 비움 시간 (초)
    "distraction_count": 0,  # 방해 받은 횟수
    "objects": {"person": False, "cell_phone": False, "book": False, "laptop": False},  # 감지된 객체들
    "env_status": "알 수 없음",  # 환경 상태 메시지
    "env_warning": False  # 환경 경고 여부
}  # 딕셔너리 종료


latest_frame = None  # 최신 카메라 프레임을 저장하는 전역 변수 초기화


def generate_frames():  # 비디오 스트리밍을 위한 프레임 생성 함수 (제너레이터)
    global latest_frame  # 전역 변수 latest_frame 사용 선언
    while True:  # 무한 반복
        if latest_frame is not None:  # 프레임이 존재하면
            try:  # 예외 처리 시작
                ret, buffer = cv2.imencode('.jpg', latest_frame, [cv2.IMWRITE_JPEG_QUALITY, 80])  # 프레임을 JPEG로 인코딩 (품질 80%)
                if ret:  # 인코딩 성공하면
                    frame_bytes = buffer.tobytes()  # 버퍼를 바이트로 변환
                    yield (b'--frame\r\n'  # MJPEG 스트리밍 프레임 구분자
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')  # HTTP 헤더와 이미지 데이터 전송
            except Exception as e:  # 예외 발생 시
                print(f"[비디오 스트림 에러] {e}")  # 에러 메시지 출력
                pass  # 조용히 무시하고 계속 진행
        time.sleep(0.05)  # 0.05초(50ms) 대기 (약 20fps)


@app.route("/")  # 루트 URL (/)에 대한 라우트 데코레이터
def index():  # 메인 페이지 핸들러 함수
    return render_template("index.html")  # index.html 템플릿 렌더링하여 반환


@app.route("/video_feed")  # /video_feed URL에 대한 라우트 데코레이터
def video_feed():  # 비디오 피드 핸들러 함수
    return Response(generate_frames(), mimetype="multipart/x-mixed-replace; boundary=frame")  # MJPEG 스트리밍 응답 반환 (프레임 생성기 사용)


@app.route("/api/status")  # /api/status URL에 대한 라우트 데코레이터 (REST API)
def api_status():  # 상태 정보 API 핸들러 함수
    return jsonify(current_state)  # current_state 딕셔너리를 JSON 형태로 변환하여 반환


def run_server():  # 서버 실행 함수
    print("[Flask] 서버 시작 - http://0.0.0.0:8080")  # 서버 시작 메시지 출력
    print(f"[Flask] Static 폴더: {os.path.abspath(app.static_folder)}")  # 정적 파일 폴더의 절대 경로 출력
    print(f"[Flask] Template 폴더: {os.path.abspath(app.template_folder)}")  # 템플릿 폴더의 절대 경로 출력
    app.run(host="0.0.0.0", port=8080, debug=False, threaded=True, use_reloader=False)  # Flask 서버 실행 (모든 IP에서 접근 가능, 포트 8080, 디버그 모드 끔, 멀티스레드 활성화, 자동 리로더 비활성화)
