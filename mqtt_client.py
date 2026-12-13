import json  # JSON 데이터 변환을 위한 라이브러리
import paho.mqtt.client as mqtt  # MQTT 프로토콜 통신을 위한 paho-mqtt 라이브러리


class MQTTClient:  # MQTT 클라이언트 클래스 정의
    def __init__(self, broker_host="localhost", broker_port=1883, topic_status="study/status"):  # 생성자: 브로커 주소, 포트, 토픽을 매개변수로 받음
        self.broker_host = broker_host  # MQTT 브로커 호스트 주소 저장 (기본값: localhost)
        self.broker_port = broker_port  # MQTT 브로커 포트 번호 저장 (기본값: 1883)
        self.topic_status = topic_status  # 상태 정보를 발행할 토픽 이름 저장 (기본값: study/status)
        self.client = mqtt.Client()  # MQTT 클라이언트 객체 생성
        try:  # 예외 처리 시작
            self.client.connect(self.broker_host, self.broker_port, 60)  # MQTT 브로커에 연결 (keepalive: 60초)
            self.client.loop_start()  # 백그라운드에서 네트워크 루프 시작 (비동기 통신)
            print(f"[MQTT] 연결 성공: {self.broker_host}:{self.broker_port}")  # 연결 성공 메시지 출력
        except Exception as e:  # 예외 발생 시
            print(f"[MQTT 경고] {e}")  # 경고 메시지 출력 (연결 실패해도 프로그램은 계속 실행)

    def publish_status(self, state_dict):  # 상태 정보를 발행하는 메서드
        try:  # 예외 처리 시작
            payload = json.dumps(state_dict, ensure_ascii=False)  # 딕셔너리를 JSON 문자열로 변환 (한글 유지)
            self.client.publish(self.topic_status, payload, qos=0, retain=False)  # 토픽에 메시지 발행 (QoS 0: 최대 1회 전송, retain=False: 메시지 보관 안 함)
        except:  # 예외 발생 시
            pass  # 조용히 무시 (발행 실패해도 프로그램 계속 실행)

    def stop(self):  # MQTT 클라이언트를 종료하는 메서드
        try:  # 예외 처리 시작
            self.client.loop_stop()  # 백그라운드 네트워크 루프 중지
            self.client.disconnect()  # 브로커와의 연결 해제
            print("[MQTT] 종료")  # 종료 메시지 출력
        except:  # 예외 발생 시
            pass  # 조용히 무시
