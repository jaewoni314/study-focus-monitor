import subprocess  # 외부 프로세스(sox, aplay 등) 실행을 위한 라이브러리
import os  # 파일 및 디렉토리 작업을 위한 라이브러리
import threading  # 멀티스레딩(백그라운드 작업)을 위한 라이브러리


class AudioManager:  # 오디오 관리 클래스 정의
    def __init__(self, sounds_dir="./sounds"):  # 생성자: 사운드 디렉토리 경로를 매개변수로 받음 (기본값: "./sounds")
        self.sounds_dir = sounds_dir  # 사운드 파일들이 저장될 디렉토리 경로 저장
        os.makedirs(sounds_dir, exist_ok=True)  # 사운드 디렉토리 생성 (이미 존재하면 에러 없이 패스)
        self.sounds = {  # 사운드 파일 경로를 담는 딕셔너리 정의 시작
            "warning": os.path.join(sounds_dir, "warning.wav"),  # 경고음 파일 경로 설정
            "distraction": os.path.join(sounds_dir, "distraction.wav"),  # 방해 경고음 파일 경로 설정
            "focus_start": os.path.join(sounds_dir, "focus_start.wav"),  # 집중 시작음 파일 경로 설정
            "beep": os.path.join(sounds_dir, "beep.wav"),  # 비프음 파일 경로 설정
        }  # 딕셔너리 정의 종료
        self._generate_sound_files()  # 사운드 파일 생성 메서드 호출
        print("[오디오] 초기화 완료")  # 초기화 완료 메시지 출력

    def _generate_sound_files(self):  # 사운드 파일을 생성하는 private 메서드
        """sox로 사운드 파일 생성 (볼륨 증가)"""  # 메서드 설명 문자열
        try:  # 예외 처리 시작
            for name, path in self.sounds.items():  # 딕셔너리의 각 사운드 이름과 경로를 순회
                if not os.path.exists(path):  # 파일이 존재하지 않으면
                    freq = {  # 각 사운드의 주파수를 정의하는 딕셔너리 시작
                        "warning": "1000",  # 경고음 주파수: 1000Hz
                        "distraction": "800",  # 방해 경고음 주파수: 800Hz
                        "focus_start": "600",  # 집중 시작음 주파수: 600Hz
                        "beep": "1200"  # 비프음 주파수: 1200Hz
                    }[name]  # 현재 사운드 이름에 해당하는 주파수 가져오기

                    dur = {  # 각 사운드의 지속 시간을 정의하는 딕셔너리 시작
                        "warning": "0.3",  # 경고음 지속 시간: 0.3초
                        "distraction": "0.6",  # 방해 경고음 지속 시간: 0.6초
                        "focus_start": "0.4",  # 집중 시작음 지속 시간: 0.4초
                        "beep": "0.2"  # 비프음 지속 시간: 0.2초
                    }[name]  # 현재 사운드 이름에 해당하는 지속 시간 가져오기

                    # gain 값을 높여서 볼륨 증가 (-5 → 5)
                    subprocess.run(  # sox 명령어를 실행하여 사운드 파일 생성
                        ["sox", "-n", path, "synth", dur, "sine", freq, "gain", "5"],  # sox 명령어와 인자들 (입력 없음, 출력 경로, 합성, 지속시간, 사인파, 주파수, 게인 5)
                        check=False,  # 명령어 실패 시 예외를 발생시키지 않음
                        stdout=subprocess.DEVNULL,  # 표준 출력을 버림 (화면에 출력 안 함)
                        stderr=subprocess.DEVNULL  # 표준 에러를 버림 (에러 메시지 출력 안 함)
                    )  # subprocess.run 종료
                    print(f"[오디오] {name} 생성 완료")  # 사운드 파일 생성 완료 메시지 출력
        except Exception as e:  # 예외 발생 시
            print(f"[오디오] sox 에러: {e}")  # 에러 메시지 출력

    def _play(self, sound_file):  # 사운드 파일을 재생하는 private 메서드
        """aplay로 소리 재생 (볼륨 최대)"""  # 메서드 설명 문자열
        def play_thread():  # 백그라운드에서 실행될 재생 함수 정의
            try:  # 예외 처리 시작
                # -q 제거하고 볼륨 관련 옵션 없이 재생
                subprocess.run(  # aplay 명령어를 실행하여 소리 재생
                    ["aplay", sound_file],  # aplay 명령어와 재생할 파일 경로
                    check=False,  # 명령어 실패 시 예외를 발생시키지 않음
                    stdout=subprocess.DEVNULL,  # 표준 출력을 버림
                    stderr=subprocess.DEVNULL  # 표준 에러를 버림
                )  # subprocess.run 종료
            except Exception as e:  # 예외 발생 시
                print(f"[오디오 재생 에러] {e}")  # 에러 메시지 출력

        if os.path.exists(sound_file):  # 사운드 파일이 존재하면
            threading.Thread(target=play_thread, daemon=True).start()  # 백그라운드 스레드를 생성하여 재생 함수 실행 (daemon=True로 메인 프로그램 종료 시 자동 종료)
        else:  # 파일이 존재하지 않으면
            print(f"[오디오] 파일 없음: {sound_file}")  # 파일 없음 메시지 출력

    def play_focus_start(self):  # 집중 시작 소리를 재생하는 메서드
        """집중 시작 소리"""  # 메서드 설명 문자열
        print("[오디오] 집중 시작!")  # 집중 시작 메시지 출력
        self._play(self.sounds["focus_start"])  # focus_start 사운드 파일 재생

    def play_distraction(self):  # 방해 경고 소리를 재생하는 메서드
        """방해 경고 소리"""  # 메서드 설명 문자열
        print("[오디오] 방해 경고!")  # 방해 경고 메시지 출력
        self._play(self.sounds["distraction"])  # distraction 사운드 파일 재생

    def play_warning(self):  # 일반 경고 소리를 재생하는 메서드
        """일반 경고 소리"""  # 메서드 설명 문자열
        print("[오디오] 경고!")  # 경고 메시지 출력
        self._play(self.sounds["warning"])  # warning 사운드 파일 재생

    def play_beep(self):  # 비프음을 재생하는 메서드
        """비프음"""  # 메서드 설명 문자열
        print("[오디오] 비프!")  # 비프 메시지 출력
        self._play(self.sounds["beep"])  # beep 사운드 파일 재생
