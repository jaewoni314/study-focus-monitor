import cv2  # OpenCV 라이브러리 (컴퓨터 비전 및 이미지 처리용)
import numpy as np  # NumPy 라이브러리 (수치 연산용)


class YOLODetector:  # YOLO 객체 탐지기 클래스 정의
    def __init__(self, weights_path="yolov4-tiny.weights", config_path="yolov4-tiny.cfg", names_path="coco.names"):  # 생성자: 가중치, 설정, 클래스 이름 파일 경로를 매개변수로 받음
        print("[YOLO] 모델 로딩 중...")  # 모델 로딩 시작 메시지 출력
        self.net = cv2.dnn.readNet(weights_path, config_path)  # YOLO 신경망 모델 로드 (가중치 + 설정 파일)
        self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)  # OpenCV를 백엔드로 설정
        self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)  # CPU를 연산 장치로 설정
        with open(names_path, "r") as f:  # 클래스 이름 파일 열기 (읽기 모드)
            self.classes = [line.strip() for line in f.readlines()]  # 각 줄을 읽어 클래스 이름 리스트 생성 (앞뒤 공백 제거)
        layer_names = self.net.getLayerNames()  # 신경망의 모든 레이어 이름 가져오기
        unconnected = self.net.getUnconnectedOutLayers()  # 출력 레이어의 인덱스 가져오기
        if len(unconnected.shape) == 1:  # unconnected가 1차원 배열이면
            self.output_layers = [layer_names[i - 1] for i in unconnected]  # 인덱스를 사용해 출력 레이어 이름 리스트 생성 (인덱스는 1부터 시작하므로 -1)
        else:  # unconnected가 2차원 배열이면
            self.output_layers = [layer_names[i[0] - 1] for i in unconnected]  # 첫 번째 원소를 사용해 출력 레이어 이름 리스트 생성

        # 카메라 설정 (해상도 낮춤 + FPS 최적화)
        self.cap = cv2.VideoCapture(0, cv2.CAP_V4L2)  # 카메라 객체 생성 (0번 카메라, V4L2 백엔드 사용)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)  # 프레임 너비를 320픽셀로 설정
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)  # 프레임 높이를 240픽셀로 설정
        self.cap.set(cv2.CAP_PROP_FPS, 30)  # 초당 프레임 수를 30으로 설정
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # 버퍼 크기를 1로 설정 (지연 최소화)

        print("[YOLO] 초기화 완료 (해상도: 320x240)")  # 초기화 완료 메시지 출력

    def get_frame(self):  # 카메라에서 프레임을 가져오는 메서드
        ret, frame = self.cap.read()  # 카메라에서 한 프레임 읽기 (ret: 성공 여부, frame: 이미지 데이터)
        return frame if ret else None  # 성공하면 프레임 반환, 실패하면 None 반환

    def detect(self, frame):  # 프레임에서 객체를 탐지하는 메서드
        h, w = frame.shape[:2]  # 프레임의 높이(h)와 너비(w) 추출
        blob = cv2.dnn.blobFromImage(frame, 1/255.0, (320, 320), swapRB=True, crop=False)  # 프레임을 YOLO 입력 형식(blob)으로 변환 (정규화: 0~1, 크기: 320x320, RGB↔BGR 변환, 크롭 안 함)
        self.net.setInput(blob)  # 신경망에 입력 데이터 설정
        outs = self.net.forward(self.output_layers)  # 순전파 실행하여 출력 레이어의 결과 가져오기

        boxes, confidences, class_ids = [], [], []  # 바운딩 박스, 신뢰도, 클래스 ID를 저장할 리스트 초기화
        for out in outs:  # 각 출력 레이어에 대해
            for det in out:  # 각 탐지 결과에 대해
                scores = det[5:]  # 클래스별 점수 배열 추출 (인덱스 5부터 끝까지)
                cid = np.argmax(scores)  # 가장 높은 점수의 클래스 ID 찾기
                conf = scores[cid]  # 해당 클래스의 신뢰도 가져오기
                if conf > 0.35:  # 신뢰도가 0.35(35%)보다 높으면
                    cx, cy, bw, bh = int(det[0]*w), int(det[1]*h), int(det[2]*w), int(det[3]*h)  # 중심 좌표(cx, cy)와 너비(bw), 높이(bh)를 픽셀 단위로 변환
                    x, y = int(cx - bw/2), int(cy - bh/2)  # 좌측 상단 좌표 계산 (중심 좌표에서 너비/높이의 절반을 뺌)
                    boxes.append([x, y, bw, bh])  # 바운딩 박스 추가
                    confidences.append(float(conf))  # 신뢰도 추가
                    class_ids.append(cid)  # 클래스 ID 추가

        idxs = cv2.dnn.NMSBoxes(boxes, confidences, 0.35, 0.4)  # Non-Maximum Suppression으로 중복 박스 제거 (신뢰도 임계값: 0.35, IoU 임계값: 0.4)
        detected = {"person": False, "cell_phone": False, "book": False, "laptop": False}  # 탐지된 객체 딕셔너리 초기화

        if len(idxs) > 0:  # NMS 후 남은 박스가 있으면
            for i in idxs.flatten():  # 각 인덱스에 대해 (flatten: 1차원 배열로 변환)
                x, y, bw, bh = boxes[i]  # 해당 박스의 좌표와 크기 가져오기
                cid = class_ids[i]  # 해당 박스의 클래스 ID 가져오기
                label = self.classes[cid] if 0 <= cid < len(self.classes) else str(cid)  # 클래스 이름 가져오기 (범위 벗어나면 ID를 문자열로)
                conf = confidences[i]  # 해당 박스의 신뢰도 가져오기
                color = (100, 100, 100)  # 기본 색상 설정 (회색: BGR)

                if label == "person":  # 사람이 탐지되면
                    detected["person"] = True  # person 플래그를 True로 설정
                    color = (0, 255, 0)  # 초록색으로 표시
                elif label == "cell phone":  # 스마트폰이 탐지되면
                    detected["cell_phone"] = True  # cell_phone 플래그를 True로 설정
                    color = (0, 0, 255)  # 빨간색으로 표시
                elif label == "book":  # 책이 탐지되면
                    detected["book"] = True  # book 플래그를 True로 설정
                    color = (255, 255, 0)  # 노란색(청록색)으로 표시
                elif label == "laptop":  # 노트북이 탐지되면
                    detected["laptop"] = True  # laptop 플래그를 True로 설정
                    color = (255, 0, 255)  # 마젠타색으로 표시

                cv2.rectangle(frame, (x, y), (x + bw, y + bh), color, 1)  # 프레임에 바운딩 박스 그리기 (좌측 상단, 우측 하단, 색상, 선 두께)
                cv2.putText(frame, f"{label}", (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)  # 프레임에 레이블 텍스트 그리기 (위치, 폰트, 크기, 색상, 두께)

        return detected, frame  # 탐지된 객체 딕셔너리와 주석 처리된 프레임 반환

    def release(self):  # 카메라 리소스를 해제하는 메서드
        self.cap.release()  # 카메라 객체 해제
        print("[YOLO] 카메라 해제 완료")  # 해제 완료 메시지 출력
