import threading  # 멀티스레딩(백그라운드 작업)을 위한 라이브러리
import time  # 시간 지연 및 측정 함수 사용을 위한 라이브러리
import RPi.GPIO as GPIO  # 라즈베리파이 GPIO 제어를 위한 라이브러리
from hardware import HardwareController  # 하드웨어 제어 클래스 임포트
from yolo_detect import YOLODetector  # YOLO 객체 탐지 클래스 임포트
from audio_manager import AudioManager  # 오디오 관리 클래스 임포트
from mqtt_client import MQTTClient  # MQTT 통신 클라이언트 클래스 임포트
import web_server  # 웹 서버 모듈 임포트


class StudyMonitoringSystem:  # 공부 모니터링 시스템 클래스 정의
    def __init__(self):  # 생성자: 객체 생성 시 자동 실행
        print("="*60)  # 구분선 출력 (= 기호 60개)
        print("공부 집중 모니터링 시스템")  # 시스템 타이틀 출력
        print("="*60)  # 구분선 출력
        self.hw = HardwareController()  # 하드웨어 컨트롤러 객체 생성
        self.yolo = YOLODetector()  # YOLO 탐지기 객체 생성
        self.audio = AudioManager()  # 오디오 관리자 객체 생성
        self.mqtt = MQTTClient()  # MQTT 클라이언트 객체 생성
        self.focus_start = None  # 집중 시작 시간 초기화 (None = 집중 상태 아님)
        self.absent_start = None  # 자리 비움 시작 시간 초기화
        self.total_focus = 0  # 총 집중 시간(초) 초기화
        self.total_absent = 0  # 총 자리 비움 시간(초) 초기화
        self.distraction_count = 0  # 방해 받은 횟수 초기화
        self.temp_min, self.temp_max = 20, 23  # 적정 온도 범위 설정 (20~23°C)
        self.hum_min, self.hum_max = 40, 60  # 적정 습도 범위 설정 (40~60%)
        self.phone_seen_start = None  # 스마트폰 감지 시작 시간 초기화
        self.phone_threshold = 5  # 스마트폰 지속 시간 임계값 (5초)
        self.prev_status = None  # 이전 상태 저장 변수 초기화
        self.running = True  # 시스템 실행 상태 플래그 (True = 실행 중)

        # 적정 거리 범위
        self.distance_min = 30  # 최소 적정 거리 (30cm)
        self.distance_max = 50  # 최대 적정 거리 (50cm)

        # 거리 경고 관련
        self.distance_warning_start = None  # 거리 경고 시작 시간 초기화
        self.distance_warning_threshold = 3  # 거리 경고 임계값 (3초)
        self.last_distance_warning = 0  # 마지막 거리 경고 시간 초기화
        self.distance_warning_cooldown = 10  # 거리 경고 쿨다운 시간 (10초마다 한 번만 경고)

        print("[시스템] 초기화 완료")  # 초기화 완료 메시지 출력

    def check_environment(self, temp, hum):  # 환경(온습도) 상태를 체크하는 메서드
        if temp is None or hum is None:  # 온도나 습도 값이 없으면
            return {"is_bad": False, "message": "센서 데이터 없음"}  # 센서 데이터 없음 반환
        temp_ok = self.temp_min <= temp <= self.temp_max  # 온도가 적정 범위 내인지 체크
        hum_ok = self.hum_min <= hum <= self.hum_max  # 습도가 적정 범위 내인지 체크
        if temp_ok and hum_ok:  # 온도와 습도 모두 적정하면
            return {"is_bad": False, "message": "양호 (최적 범위)"}  # 양호 상태 반환
        elif not temp_ok:  # 온도가 적정하지 않으면
            if temp < self.temp_min:  # 온도가 너무 낮으면
                return {"is_bad": True, "message": f" 온도 너무 낮음 ({temp}°C)"}  # 낮은 온도 경고 반환
            else:  # 온도가 너무 높으면
                return {"is_bad": True, "message": f" 온도 너무 높음 ({temp}°C)"}  # 높은 온도 경고 반환
        else:  # 습도가 적정하지 않으면
            if hum < self.hum_min:  # 습도가 너무 낮으면
                return {"is_bad": True, "message": f" 습도 너무 낮음 ({hum}%)"}  # 낮은 습도 경고 반환
            else:  # 습도가 너무 높으면
                return {"is_bad": True, "message": f" 습도 너무 높음 ({hum}%)"}  # 높은 습도 경고 반환

    def check_distance(self, distance):  # 거리 상태를 체크하는 메서드
        """거리 체크 (30~50cm가 적정)"""  # 메서드 설명 문자열
        if distance > 100:  # 거리가 100cm 이상이면
            return {"is_good": False, "message": " 자리 비움", "warning": False}  # 자리 비움 상태 반환 (경고 아님)
        elif distance < self.distance_min:  # 거리가 최소값보다 작으면
            return {"is_good": False, "message": f" 너무 가까움 ({distance:.1f}cm) - 뒤로 가세요", "warning": True}  # 너무 가까움 경고 반환
        elif distance > self.distance_max:  # 거리가 최대값보다 크면
            return {"is_good": False, "message": f" 너무 멀음 ({distance:.1f}cm) - 앞으로 오세요", "warning": True}  # 너무 멀음 경고 반환
        else:  # 거리가 적정 범위 내이면
            return {"is_good": True, "message": f" 적정 거리 ({distance:.1f}cm)", "warning": False}  # 적정 거리 상태 반환

    def handle_distance_warning(self, distance_result):  # 거리 경고를 처리하는 메서드
        """거리 경고 처리"""  # 메서드 설명 문자열
        current_time = time.time()  # 현재 시간 가져오기

        # 거리가 이상한 경우
        if distance_result["warning"]:  # 거리 경고가 있으면
            if self.distance_warning_start is None:  # 경고가 처음 시작되면
                self.distance_warning_start = current_time  # 경고 시작 시간 기록
            elif current_time - self.distance_warning_start >= self.distance_warning_threshold:  # 경고가 3초 이상 지속되면
                # 3초 이상 지속되고, 마지막 경고로부터 10초 이상 지났으면 소리
                if current_time - self.last_distance_warning >= self.distance_warning_cooldown:  # 마지막 경고로부터 10초 이상 지났으면
                    print("[경고] 거리 이상! 소리 알림")  # 경고 메시지 출력
                    self.audio.play_warning()  # 경고음 재생
                    self.last_distance_warning = current_time  # 마지막 경고 시간 업데이트
        else:  # 거리가 정상이면
            # 거리가 정상이면 리셋
            self.distance_warning_start = None  # 경고 시작 시간 초기화

    def determine_status(self, detected, distance):  # 현재 상태를 판단하는 메서드
        if not detected["person"] or distance > 100:  # 사람이 감지되지 않거나 거리가 100cm 이상이면
            return "absent"  # 자리 비움 상태 반환
        if detected["cell_phone"]:  # 스마트폰이 감지되면
            if self.phone_seen_start is None:  # 스마트폰 감지가 처음이면
                self.phone_seen_start = time.time()  # 스마트폰 감지 시작 시간 기록
            elif time.time() - self.phone_seen_start >= self.phone_threshold:  # 스마트폰이 5초 이상 감지되면
                return "distracted"  # 방해 받는 상태 반환
        else:  # 스마트폰이 감지되지 않으면
            self.phone_seen_start = None  # 스마트폰 감지 시간 초기화
        if detected["book"] or detected["laptop"]:  # 책이나 노트북이 감지되면
            return "focused"  # 집중 중 상태 반환
        return "rest"  # 그 외의 경우 휴식 상태 반환

    def update_time_tracking(self, status):  # 시간 추적을 업데이트하는 메서드
        now = time.time()  # 현재 시간 가져오기
        if status == "focused":  # 집중 중 상태이면
            if self.focus_start is None:  # 집중이 처음 시작되면
                self.focus_start = now  # 집중 시작 시간 기록
            self.total_focus = int(now - self.focus_start)  # 총 집중 시간 계산 (초 단위)
        else:  # 집중 중이 아니면
            self.focus_start = None  # 집중 시작 시간 초기화
        if status == "absent":  # 자리 비움 상태이면
            if self.absent_start is None:  # 자리 비움이 처음 시작되면
                self.absent_start = now  # 자리 비움 시작 시간 기록
            self.total_absent = int(now - self.absent_start)  # 총 자리 비움 시간 계산
        else:  # 자리에 있으면
            self.absent_start = None  # 자리 비움 시작 시간 초기화

    def on_status_change(self, new_status):  # 상태 변경 시 호출되는 메서드
        if new_status == self.prev_status:  # 상태가 이전과 같으면
            return  # 아무 작업도 하지 않고 리턴
        if new_status == "focused":  # 집중 상태로 변경되면
            self.audio.play_focus_start()  # 집중 시작 소리 재생
        elif new_status == "distracted":  # 방해 받는 상태로 변경되면
            self.distraction_count += 1  # 방해 받은 횟수 1 증가
            self.audio.play_distraction()  # 방해 경고 소리 재생
        self.prev_status = new_status  # 이전 상태를 현재 상태로 업데이트

    def monitoring_loop(self):  # 모니터링 루프 메서드 (계속 반복 실행)
        print("[모니터링] 시작...")  # 모니터링 시작 메시지 출력
        frame_count = 0  # 프레임 카운터 초기화
        last_detected = {"person": False, "cell_phone": False, "book": False, "laptop": False}  # 마지막 감지 결과 초기화
        last_annotated = None  # 마지막 주석 처리된 프레임 초기화
        blink_state = False  # LED 깜빡임 상태 초기화 (False = 꺼짐)
        last_blink_time = time.time()  # 마지막 깜빡임 시간 초기화

        object_history = {  # 객체 감지 히스토리 딕셔너리 초기화
            "book": {"last_seen": 0},  # 책 마지막 감지 시간
            "laptop": {"last_seen": 0},  # 노트북 마지막 감지 시간
            "cell_phone": {"last_seen": 0}  # 스마트폰 마지막 감지 시간
        }  # 딕셔너리 종료
        hold_time = 3.0  # 객체 홀드 시간 (3초 동안 감지 유지)

        while self.running:  # 시스템이 실행 중인 동안 계속 반복
            try:  # 예외 처리 시작
                frame = self.yolo.get_frame()  # YOLO에서 카메라 프레임 가져오기
                if frame is None:  # 프레임을 가져오지 못했으면
                    time.sleep(0.1)  # 0.1초 대기
                    continue  # 다음 반복으로 건너뛰기

                frame_count += 1  # 프레임 카운터 1 증가
                current_time = time.time()  # 현재 시간 가져오기

                if frame_count % 3 == 0:  # 3프레임마다 한 번씩만 객체 탐지 수행 (성능 최적화)
                    detected, annotated = self.yolo.detect(frame)  # YOLO로 객체 탐지 수행

                    for obj in ["book", "laptop", "cell_phone"]:  # 각 객체에 대해
                        if detected[obj]:  # 객체가 감지되면
                            object_history[obj]["last_seen"] = current_time  # 마지막 감지 시간 업데이트
                        else:  # 객체가 감지되지 않으면
                            if current_time - object_history[obj]["last_seen"] < hold_time:  # 마지막 감지로부터 3초가 안 지났으면
                                detected[obj] = True  # 여전히 감지된 것으로 처리 (일시적인 미감지 방지)

                    last_detected = detected  # 마지막 감지 결과 저장
                    last_annotated = annotated  # 마지막 주석 처리된 프레임 저장
                else:  # 3프레임이 아니면
                    detected = last_detected  # 이전 감지 결과 사용
                    annotated = last_annotated if last_annotated is not None else frame  # 이전 주석 프레임 사용 (없으면 원본 프레임)

                distance = self.hw.measure_distance()  # 초음파 센서로 거리 측정
                temp, hum = self.hw.read_temperature_humidity()  # HTU21D 센서로 온습도 측정
                status = self.determine_status(detected, distance)  # 현재 상태 판단
                self.on_status_change(status)  # 상태 변경 처리
                self.update_time_tracking(status)  # 시간 추적 업데이트
                env_result = self.check_environment(temp, hum)  # 환경 상태 체크
                distance_result = self.check_distance(distance)  # 거리 상태 체크

                # 거리 경고 처리
                self.handle_distance_warning(distance_result)  # 거리 경고 처리 메서드 호출

                if status == "distracted":  # 방해 받는 상태이면
                    if current_time - last_blink_time >= 0.5:  # 마지막 깜빡임으로부터 0.5초가 지났으면
                        blink_state = not blink_state  # 깜빡임 상태 토글 (True ↔ False)
                        GPIO.output(self.hw.led1_pin, 1 if blink_state else 0)  # LED1 상태 변경
                        GPIO.output(self.hw.led2_pin, 1 if blink_state else 0)  # LED2 상태 변경
                        last_blink_time = current_time  # 마지막 깜빡임 시간 업데이트
                elif status == "focused":  # 집중 중 상태이면
                    GPIO.output(self.hw.led1_pin, 0)  # LED1 끄기
                    GPIO.output(self.hw.led2_pin, 0)  # LED2 끄기
                elif status == "rest":  # 휴식 상태이면
                    GPIO.output(self.hw.led1_pin, 1)  # LED1 켜기
                    GPIO.output(self.hw.led2_pin, 0)  # LED2 끄기
                elif status == "absent":  # 자리 비움 상태이면
                    GPIO.output(self.hw.led1_pin, 1)  # LED1 켜기
                    GPIO.output(self.hw.led2_pin, 1)  # LED2 켜기

                state = {  # 현재 상태 정보를 담은 딕셔너리 생성
                    "status": status,  # 현재 상태 (focused/rest/distracted/absent)
                    "message": {"focused": " 집중 중", "rest": " 휴식", "distracted": " 스마트폰 방해", "absent": " 자리 비움"}[status],  # 상태 메시지
                    "distance": round(distance, 1),  # 거리 값 (소수점 첫째 자리)
                    "distance_status": distance_result["message"],  # 거리 상태 메시지
                    "distance_good": distance_result["is_good"],  # 거리 적정 여부
                    "temperature": temp,  # 온도 값
                    "humidity": hum,  # 습도 값
                    "focus_time": self.total_focus,  # 총 집중 시간
                    "absent_time": self.total_absent,  # 총 자리 비움 시간
                    "distraction_count": self.distraction_count,  # 방해 받은 횟수
                    "objects": detected,  # 감지된 객체들
                    "env_status": env_result["message"],  # 환경 상태 메시지
                    "env_warning": env_result["is_bad"]  # 환경 경고 여부
                }  # 딕셔너리 종료

                web_server.current_state = state  # 웹 서버의 현재 상태 업데이트
                web_server.latest_frame = annotated  # 웹 서버의 최신 프레임 업데이트
                self.mqtt.publish_status(state)  # MQTT를 통해 상태 정보 발행

                print(f"[상태] {state['message']} | {distance_result['message']} | T={temp}°C H={hum}% | 환경: {env_result['message']}")  # 현재 상태 콘솔 출력

                time.sleep(0.1)  # 0.1초 대기 (CPU 사용률 조절)

            except Exception as e:  # 예외 발생 시
                print(f"[에러] {e}")  # 에러 메시지 출력
                time.sleep(1)  # 1초 대기 후 재시도

    def run(self):  # 시스템 실행 메서드
        try:  # 예외 처리 시작
            t = threading.Thread(target=self.monitoring_loop)  # 모니터링 루프를 실행할 스레드 생성
            t.daemon = True  # 데몬 스레드로 설정 (메인 프로그램 종료 시 자동 종료)
            t.start()  # 스레드 시작
            print("\n[웹서버] http://라즈베리파이IP:8080")  # 웹 서버 주소 안내 메시지 출력
            web_server.run_server()  # 웹 서버 실행 (메인 스레드에서 실행)
        except KeyboardInterrupt:  # Ctrl+C 입력 시
            print("\n[종료] 시스템 종료 중...")  # 종료 메시지 출력
            self.running = False  # 실행 플래그를 False로 변경하여 모니터링 루프 중지
            time.sleep(1)  # 1초 대기 (루프가 정상 종료될 시간)
            self.hw.cleanup()  # GPIO 정리
            self.yolo.release()  # YOLO 리소스 해제
            self.mqtt.stop()  # MQTT 클라이언트 중지
            print("[종료] 완료")  # 종료 완료 메시지 출력


if __name__ == "__main__":  # 이 파일이 직접 실행될 때만 아래 코드 실행
    system = StudyMonitoringSystem()  # 시스템 객체 생성
    system.run()  # 시스템 실행
