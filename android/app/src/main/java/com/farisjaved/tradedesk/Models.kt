package com.farisjaved.tradedesk

import org.json.JSONObject

data class Lead(
    val id: Long, val trade: String, val channel: String, val job: String,
    val urgency: String, val preferredTime: String, val status: String,
    val score: Int, val band: String, val replyDraft: String,
    val customerName: String, val customerPhone: String, val customerEmail: String,
    val messageStatus: String
) {
    val isTerminal get() = status == "Won" || status == "Lost"
    companion object {
        fun fromJson(o: JSONObject) = Lead(
            o.optLong("id"), o.optString("trade"), o.optString("channel"), o.optString("job"),
            o.optString("urgency"), o.optString("preferred_time"), o.optString("status", "New"),
            o.optInt("score"), o.optString("band"), o.optString("reply_draft"),
            o.optString("customer_name"), o.optString("customer_phone"),
            o.optString("customer_email"), o.optString("message_status")
        )
    }
}

object LeadRules {
    val trades = listOf("Plumbing & heating", "Electrical", "Roofing", "Drainage", "Building", "Locksmith", "Landscaping")
    val channels = listOf("Missed call", "SMS", "WhatsApp", "Web chat", "Email")
    val urgencies = listOf("Emergency", "Today", "This week", "Flexible")
    val statuses = listOf("New", "Replied", "Booked", "Won", "Lost")
    fun nextStatuses(current: String): List<String> =
        if (current == "Won" || current == "Lost") emptyList() else statuses.filter { it != current }
    fun bandFor(score: Int) = when { score >= 75 -> "Hot"; score >= 45 -> "Warm"; else -> "Cool" }
    fun validPassword(p: String) = p.length >= 10
    fun validEmail(e: String) = e.contains("@") && e.substringAfter("@").contains(".")
}
