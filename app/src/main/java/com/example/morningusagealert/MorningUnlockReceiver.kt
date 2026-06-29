package com.example.morningusagealert

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.telephony.SmsManager
import android.widget.Toast
import java.time.LocalTime

class MorningUnlockReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != Intent.ACTION_USER_PRESENT) return

        val shared = context.getSharedPreferences("monitor_prefs", Context.MODE_PRIVATE)
        val enabled = shared.getBoolean("monitoring_enabled", false)
        val phoneNumber = shared.getString("parent_phone", "")

        if (!enabled || phoneNumber.isNullOrEmpty()) return

        val now = LocalTime.now()
        if (now.isAfter(LocalTime.of(5, 59)) && now.isBefore(LocalTime.of(9, 0))) {
            try {
                SmsManager.getDefault().sendTextMessage(
                    phoneNumber,
                    null,
                    "아침에 휴대폰을 사용하였습니다.",
                    null,
                    null
                )
                Toast.makeText(context, "부모님에게 아침 알림 메시지를 보냈습니다.", Toast.LENGTH_SHORT).show()
            } catch (ex: Exception) {
                Toast.makeText(context, "메시지 전송에 실패했습니다.", Toast.LENGTH_LONG).show()
            }
        }
    }
}
