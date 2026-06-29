const parentPhoneInput = document.getElementById('parentPhone');
const alertMessageInput = document.getElementById('alertMessage');
const startButton = document.getElementById('startButton');
const stopButton = document.getElementById('stopButton');
const testButton = document.getElementById('testButton');
const status = document.getElementById('status');

let monitoring = false;
let alertInterval = null;

const setStatus = (text) => {
  status.textContent = text;
};

const sendAlert = async () => {
  const phoneNumber = parentPhoneInput.value.trim();
  const message = alertMessageInput.value.trim();

  if (!phoneNumber || !message) {
    setStatus('전화번호와 메시지를 모두 입력해주세요.');
    return;
  }

  try {
    const response = await fetch('/send-alert', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ phoneNumber, message }),
    });
    const data = await response.json();
    if (response.ok) {
      setStatus('부모님께 알림 메시지를 전송했습니다.');
    } else {
      setStatus(`전송 실패: ${data.error}`);
    }
  } catch (error) {
    setStatus(`전송 오류: ${error.message}`);
  }
};

const isMorning = () => {
  const now = new Date();
  const hours = now.getHours();
  return hours >= 6 && hours < 9;
};

const startMonitoring = () => {
  if (monitoring) return;
  monitoring = true;
  setStatus('아침 모니터링이 시작되었습니다.');

  alertInterval = setInterval(() => {
    if (isMorning()) {
      sendAlert();
    }
  }, 60000);

  if (isMorning()) {
    sendAlert();
  }
};

const stopMonitoring = () => {
  monitoring = false;
  if (alertInterval) {
    clearInterval(alertInterval);
    alertInterval = null;
  }
  setStatus('모니터링이 중지되었습니다.');
};

startButton.addEventListener('click', startMonitoring);
stopButton.addEventListener('click', stopMonitoring);
testButton.addEventListener('click', sendAlert);
