package com.example.morningusagealert

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.telephony.SmsManager
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import com.example.morningusagealert.databinding.ActivityMainBinding
import java.time.LocalTime

class MainActivity : AppCompatActivity() {
    private lateinit var binding: ActivityMainBinding

    private val smsPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) {
            Toast.makeText(this, "문자 전송 권한이 허용되었습니다.", Toast.LENGTH_SHORT).show()
        } else {
            Toast.makeText(this, "문자 전송 권한이 필요합니다.", Toast.LENGTH_LONG).show()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        binding.startButton.setOnClickListener {
            val phoneNumber = binding.parentPhoneEditText.text.toString().trim()
            if (phoneNumber.isEmpty()) {
                Toast.makeText(this, "부모님 전화번호를 입력해주세요.", Toast.LENGTH_SHORT).show()
                return@setOnClickListener
            }

            val shared = getSharedPreferences("monitor_prefs", MODE_PRIVATE)
            shared.edit()
                .putString("parent_phone", phoneNumber)
                .putBoolean("monitoring_enabled", true)
                .apply()

            requestSmsPermissionIfNeeded()
            Toast.makeText(this, "아침 모니터링이 시작되었습니다.", Toast.LENGTH_SHORT).show()
        }

        binding.stopButton.setOnClickListener {
            getSharedPreferences("monitor_prefs", MODE_PRIVATE)
                .edit()
                .putBoolean("monitoring_enabled", false)
                .apply()

            Toast.makeText(this, "아침 모니터링이 중지되었습니다.", Toast.LENGTH_SHORT).show()
        }

        binding.sendTestButton.setOnClickListener {
            sendMorningMessage("테스트 메시지: 아침에 휴대폰을 사용했습니다.")
        }
    }

    override fun onResume() {
        super.onResume()
        if (isMorning() && isMonitoringEnabled()) {
            sendMorningMessage("아침에 휴대폰을 사용하고 있습니다.")
        }
    }

    private fun sendMorningMessage(message: String) {
        val shared = getSharedPreferences("monitor_prefs", MODE_PRIVATE)
        val phoneNumber = shared.getString("parent_phone", "")
        if (phoneNumber.isNullOrEmpty()) {
            Toast.makeText(this, "부모님 전화번호를 먼저 설정해주세요.", Toast.LENGTH_SHORT).show()
            return
        }

        if (checkSelfPermission(Manifest.permission.SEND_SMS) != PackageManager.PERMISSION_GRANTED) {
            Toast.makeText(this, "SMS 권한이 필요합니다.", Toast.LENGTH_LONG).show()
            requestSmsPermissionIfNeeded()
            return
        }

        try {
            SmsManager.getDefault().sendTextMessage(phoneNumber, null, message, null, null)
            Toast.makeText(this, "부모님께 알림 메시지를 보냈습니다.", Toast.LENGTH_SHORT).show()
        } catch (ex: Exception) {
            Toast.makeText(this, "메시지 전송에 실패했습니다: ${ex.message}", Toast.LENGTH_LONG).show()
        }
    }

    private fun requestSmsPermissionIfNeeded() {
        if (checkSelfPermission(Manifest.permission.SEND_SMS) != PackageManager.PERMISSION_GRANTED) {
            smsPermissionLauncher.launch(Manifest.permission.SEND_SMS)
        }
    }

    private fun isMonitoringEnabled(): Boolean {
        return getSharedPreferences("monitor_prefs", MODE_PRIVATE)
            .getBoolean("monitoring_enabled", false)
    }

    private fun isMorning(): Boolean {
        val now = LocalTime.now()
        return now.isAfter(LocalTime.of(5, 59)) && now.isBefore(LocalTime.of(9, 0))
    }
}
