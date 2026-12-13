import RPi.GPIO as GPIO  # 라즈베리파이 GPIO 제어를 위한 라이브러리
import time  # 시간 지연 함수 사용을 위한 라이브러리
import busio  # I2C 통신을 위한 busio 라이브러리
from adafruit_htu21d import HTU21D  # HTU21D 온습도 센서 제어 라이브러리


class HardwareController:  # 하드웨어 제어 클래스 정의
    def __init__(self):  # 생성자: 객체 생성 시 자동 실행
        GPIO.setmode(GPIO.BCM)  # GPIO 핀 번호 모드를 BCM 방식으로 설정 (GPIO 번호 사용)
        GPIO.setwarnings(False)  # GPIO 경고 메시지 비활성화

        # 과제6 핀
        self.trig_pin = 20  # 초음파 센서의 Trigger 핀을 GPIO 20번으로 설정
        self.echo_pin = 16  # 초음파 센서의 Echo 핀을 GPIO 16번으로 설정
        self.led1_pin = 5  # 첫 번째 LED를 GPIO 5번으로 설정
        self.led2_pin = 6  # 두 번째 LED를 GPIO 6번으로 설정

        # HTU21D 온습도 센서 초기화
        sda = 2  # I2C SDA 핀을 GPIO2번으로 설정 (데이터 라인)
        scl = 3  # I2C SCL 핀을 GPIO3번으로 설정 (클럭 라인)
        self.i2c = busio.I2C(scl, sda)  # I2C 버스 객체 생성
        self.sensor = HTU21D(self.i2c)  # HTU21D 센서 객체 생성

        self._setup_gpio()  # GPIO 핀 초기 설정 메서드 호출
        print("[하드웨어] 초기화 완료 (HTU21D 센서)")  # 초기화 완료 메시지 출력

    def _setup_gpio(self):  # GPIO 핀 설정을 위한 private 메서드
        GPIO.setup(self.trig_pin, GPIO.OUT)  # Trigger 핀을 출력 모드로 설정
        GPIO.setup(self.echo_pin, GPIO.IN)  # Echo 핀을 입력 모드로 설정
        GPIO.setup(self.led1_pin, GPIO.OUT)  # LED1 핀을 출력 모드로 설정
        GPIO.setup(self.led2_pin, GPIO.OUT)  # LED2 핀을 출력 모드로 설정
        GPIO.output(self.led1_pin, 0)  # LED1 초기 상태를 꺼짐(LOW)으로 설정
        GPIO.output(self.led2_pin, 0)  # LED2 초기 상태를 꺼짐(LOW)으로 설정

    def measure_distance(self):  # 초음파 센서로 거리 측정하는 메서드
        try:  # 예외 처리 시작
            GPIO.output(self.trig_pin, 0)  # Trigger 핀을 LOW로 설정하여 초기화
            time.sleep(0.2)  # 0.2초 대기 (센서 안정화)
            GPIO.output(self.trig_pin, 1)  # Trigger 핀을 HIGH로 설정
            time.sleep(0.00001)  # 10마이크로초 동안 HIGH 유지 (초음파 발생)
            GPIO.output(self.trig_pin, 0)  # Trigger 핀을 다시 LOW로 설정
            timeout = time.time() + 0.5  # 타임아웃 시간 설정 (현재 시간 + 0.5초)
            while GPIO.input(self.echo_pin) == 0:  # Echo 핀이 HIGH가 될 때까지 대기
                pulse_start = time.time()  # 초음파 발사 시작 시간 기록
                if time.time() > timeout:  # 타임아웃 체크
                    return 999  # 측정 실패 시 999 반환
            timeout = time.time() + 0.5  # Echo 신호용 타임아웃 재설정
            while GPIO.input(self.echo_pin) == 1:  # Echo 핀이 LOW가 될 때까지 대기
                pulse_end = time.time()  # 초음파 수신 종료 시간 기록
                if time.time() > timeout:  # 타임아웃 체크
                    return 999  # 측정 실패 시 999 반환
            pulse_duration = pulse_end - pulse_start  # 초음파가 왕복하는 데 걸린 시간 계산
            distance = pulse_duration * 340 * 100 / 2  # 거리 계산 (음속 340m/s, cm 단위, 왕복이므로 /2)
            return distance  # 계산된 거리 반환
        except:  # 예외 발생 시
            return 999  # 측정 실패 시 999 반환

    def read_temperature_humidity(self):  # 온습도를 읽는 메서드
        """HTU21D 센서로 온습도 읽기"""  # 메서드 설명 문자열
        try:  # 예외 처리 시작
            temp = float(self.sensor.temperature)  # 센서에서 온도 값을 읽어 실수형으로 변환
            hum = float(self.sensor.relative_humidity)  # 센서에서 습도 값을 읽어 실수형으로 변환
            return round(temp, 1), round(hum, 1)  # 소수점 첫째 자리까지 반올림하여 튜플로 반환
        except Exception as e:  # 예외 발생 시
            print(f"[온습도 에러] {e}")  # 에러 메시지 출력
            return 22.0, 50.0  # 기본값(온도 22도, 습도 50%) 반환

    def control_leds_by_status(self, status):  # 상태에 따라 LED를 제어하는 메서드
        """상태에 따른 LED 제어"""  # 메서드 설명 문자열
        if status == "focused":  # 집중 상태인 경우
            # 집중 중: 둘 다 켜기
            GPIO.output(self.led1_pin, 1)  # LED1을 켬(HIGH)
            GPIO.output(self.led2_pin, 1)  # LED2를 켬(HIGH)
        elif status == "distracted":  # 방해 받는 상태인 경우
            # 방해 받는 중: 깜빡이기는 main.py에서 처리
            pass  # 아무 동작도 하지 않음 (main.py에서 별도로 깜빡임 처리)
        else:  # 그 외의 상태(휴식, 자리 비움 등)인 경우
            # 휴식, 자리 비움: 둘 다 끄기
            GPIO.output(self.led1_pin, 0)  # LED1을 끔(LOW)
            GPIO.output(self.led2_pin, 0)  # LED2를 끔(LOW)

    def set_leds(self, state):  # LED를 직접 제어하는 메서드
        """LED 직접 제어 (깜빡임용)"""  # 메서드 설명 문자열
        GPIO.output(self.led1_pin, state)  # LED1을 전달받은 상태(0 또는 1)로 설정
        GPIO.output(self.led2_pin, state)  # LED2를 전달받은 상태(0 또는 1)로 설정

    def cleanup(self):  # GPIO 정리를 위한 메서드
        GPIO.cleanup()  # 모든 GPIO 핀 설정을 초기화하여 리소스 해제
        print("[하드웨어] GPIO 정리 완료")  # 정리 완료 메시지 출력
