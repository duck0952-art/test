const express = require('express');
const path = require('path');
const { config } = require('dotenv');

config();

const app = express();
app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));

const sendSms = async (phoneNumber, message) => {
  const accountSid = process.env.TWILIO_ACCOUNT_SID;
  const authToken = process.env.TWILIO_AUTH_TOKEN;
  const fromNumber = process.env.TWILIO_PHONE_NUMBER;

  if (!accountSid || !authToken || !fromNumber) {
    console.log('SMS not sent because Twilio is not configured.');
    console.log(`Would send to ${phoneNumber}: ${message}`);
    return { success: true, debug: true };
  }

  const client = require('twilio')(accountSid, authToken);
  const messageResult = await client.messages.create({
    body: message,
    from: fromNumber,
    to: phoneNumber,
  });
  return { success: true, sid: messageResult.sid };
};

app.post('/send-alert', async (req, res) => {
  const { phoneNumber, message } = req.body;

  if (!phoneNumber || !message) {
    return res.status(400).json({ error: 'phoneNumber and message are required' });
  }

  try {
    const result = await sendSms(phoneNumber, message);
    return res.json(result);
  } catch (error) {
    console.error('Failed to send SMS:', error);
    return res.status(500).json({ error: 'Failed to send SMS', details: error.message });
  }
});

const port = process.env.PORT || 3000;
app.listen(port, () => {
  console.log(`Morning usage alert web app running on http://localhost:${port}`);
});
