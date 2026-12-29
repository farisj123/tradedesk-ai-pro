package com.farisjaved.tradedesk

import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.widget.*
import android.app.Activity
import android.app.AlertDialog
import android.graphics.drawable.GradientDrawable
import org.json.JSONObject

class MainActivity : Activity() {
    private val api get() = (application as TradeDeskApp).api
    private lateinit var root: LinearLayout
    private lateinit var content: LinearLayout
    private var user: JSONObject? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(Color.rgb(246,248,251)) }
        root.addView(header())
        content = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(18), dp(14), dp(18), dp(28)) }
        root.addView(ScrollView(this).apply { addView(content) },
            LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
        showStartPage()
        // Brief signed start page, then check the real session.
        Handler(Looper.getMainLooper()).postDelayed({
            if (!isFinishing && !isDestroyed) {
                api.get("/api/me") { r ->
                    user = r.getOrNull()?.optJSONObject("user")
                    if (user != null) showDashboard() else showLogin()
                }
            }
        }, 1400)
    }

    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()
    private fun logoView(sizeDp: Int): ImageView = ImageView(this).apply {
        setImageResource(R.drawable.ic_logo)
        contentDescription = "TradeDesk AI Pro logo with FJ developer signature"
        scaleType = ImageView.ScaleType.FIT_CENTER
        layoutParams = LinearLayout.LayoutParams(dp(sizeDp), dp(sizeDp)).apply {
            gravity = Gravity.CENTER_HORIZONTAL
        }
    }
    private fun signatureText(size: Float = 32f, color: Int = Color.rgb(249,115,22)): TextView =
        TextView(this).apply {
            text = Branding.DEVELOPER_SIGNATURE
            textSize = size
            setTextColor(color)
            gravity = Gravity.CENTER
            // Handwritten-style developer sign.
            typeface = Typeface.create("cursive", Typeface.ITALIC)
            setPadding(0, dp(2), 0, dp(2))
        }
    private fun developerCredit(color: Int = Color.rgb(203,213,225)): TextView =
        text(Branding.DEVELOPER_CREDIT, 13f, color, true).apply { gravity = Gravity.CENTER }
    private fun header(): View = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL
        setBackgroundColor(Color.rgb(11,31,58)); setPadding(dp(14), dp(12), dp(18), dp(12))
        addView(logoView(56))
        addView(LinearLayout(this@MainActivity).apply {
            orientation = LinearLayout.VERTICAL; setPadding(dp(10), 0, 0, 0)
            addView(text(Branding.APP_NAME, 24f, Color.WHITE, true))
            addView(text(Branding.TAGLINE, 14f, Color.rgb(203,213,225)))
            addView(text("by ${Branding.DEVELOPER_NAME}", 12f, Color.rgb(251,146,60), true))
        })
    }
    /** Signed start page shown every launch before sign-in / dashboard. */
    private fun showStartPage() {
        clear()
        content.addView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER_HORIZONTAL
            background = GradientDrawable().apply {
                setColor(Color.rgb(11,31,58)); cornerRadius = dp(24).toFloat()
            }
            elevation = dp(4).toFloat()
            setPadding(dp(24), dp(28), dp(24), dp(24))
            layoutParams = LinearLayout.LayoutParams(-1, -2).apply { setMargins(0, dp(10), 0, dp(10)) }
            addView(logoView(132))
            addView(text(Branding.APP_NAME, 30f, Color.WHITE, true).apply { gravity = Gravity.CENTER })
            addView(text(Branding.TAGLINE, 16f, Color.rgb(203,213,225)).apply { gravity = Gravity.CENTER })
            addView(View(this@MainActivity).apply {
                setBackgroundColor(Color.rgb(249,115,22))
                layoutParams = LinearLayout.LayoutParams(dp(72), dp(4)).apply {
                    gravity = Gravity.CENTER_HORIZONTAL; setMargins(0, dp(16), 0, dp(12))
                }
            })
            addView(signatureText())
            addView(developerCredit())
            addView(text("${Branding.VERSION_LABEL} • ${Branding.COPYRIGHT}", 12f, Color.rgb(148,163,184))
                .apply { gravity = Gravity.CENTER })
        })
        content.addView(text("Checking your session…", 15f, Color.GRAY).apply { gravity = Gravity.CENTER })
        content.addView(text("IT Planning • Solution Delivery • IT Operations • Security & Resilience • Continual Improvement",
            12f, Color.GRAY).apply { gravity = Gravity.CENTER })
    }
    private fun text(s: String, size: Float = 16f, color: Int = Color.rgb(15,23,42), bold: Boolean = false) =
        TextView(this).apply { text = s; textSize = size; setTextColor(color); if (bold) setTypeface(typeface, Typeface.BOLD)
            setPadding(0, dp(4), 0, dp(4)) }
    private fun title(s: String) = text(s, 22f, Color.rgb(11,31,58), true)
    private fun card(block: LinearLayout.() -> Unit): View {
        val inner = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(16), dp(12), dp(16), dp(12)); block() }
        return LinearLayout(this).apply {
            background = GradientDrawable().apply { setColor(Color.WHITE); cornerRadius = dp(16).toFloat()
                setStroke(dp(1), Color.rgb(226,232,240)) }
            elevation = dp(2).toFloat()
            layoutParams = LinearLayout.LayoutParams(-1, -2).apply { setMargins(0, dp(6), 0, dp(6)) }; addView(inner) }
    }
    private fun button(label: String, primary: Boolean = true, onClick: () -> Unit) = Button(this).apply {
        text = label; isAllCaps = false; minHeight = dp(50); textSize = 15f
        background = GradientDrawable().apply { cornerRadius = dp(12).toFloat()
            setColor(if (primary) Color.rgb(249,115,22) else Color.WHITE)
            if (!primary) setStroke(dp(1), Color.rgb(11,31,58)) }
        setTextColor(if (primary) Color.WHITE else Color.rgb(11,31,58))
        layoutParams = LinearLayout.LayoutParams(-1, -2).apply { setMargins(0, dp(6), 0, dp(6)) }
        setOnClickListener { onClick() }
    }
    private fun field(hintText: String, type: Int = InputType.TYPE_CLASS_TEXT): Pair<EditText, EditText> {
        val edit = EditText(this).apply { hint = hintText; inputType = type; textSize = 16f; minHeight = dp(54)
            setPadding(dp(14), dp(10), dp(14), dp(10))
            background = GradientDrawable().apply { setColor(Color.WHITE); cornerRadius = dp(12).toFloat()
                setStroke(dp(1), Color.rgb(148,163,184)) }
            layoutParams = LinearLayout.LayoutParams(-1, -2).apply { setMargins(0, dp(5), 0, dp(5)) } }
        return edit to edit
    }
    private fun spinner(items: List<String>): Spinner = Spinner(this).apply {
        adapter = ArrayAdapter(this@MainActivity, android.R.layout.simple_spinner_dropdown_item, items)
        layoutParams = LinearLayout.LayoutParams(-1, dp(54))
    }
    private fun clear() = content.removeAllViews()
    private fun loading(msg: String) { clear(); content.addView(text(msg)) }
    private fun toast(msg: String) = Toast.makeText(this, msg, Toast.LENGTH_LONG).show()
    private fun fail(e: Throwable?) = toast(e?.message ?: "Something went wrong. Please try again.")
    private fun nav() {
        content.addView(LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER
            listOf("Home" to { showDashboard() }, "Leads" to { showLeads() },
                   "Add" to { showAddLead() }, "Tools" to { showTools() },
                   "Settings" to { showSettings() }).forEach { (label, action) ->
                addView(Button(this@MainActivity).apply {
                    background = GradientDrawable().apply { cornerRadius = dp(10).toFloat(); setColor(Color.rgb(11,31,58)) }
                    setTextColor(Color.WHITE)
                    text = label; isAllCaps = false; textSize = 12f; minWidth = 0
                    layoutParams = LinearLayout.LayoutParams(0, -2, 1f).apply { setMargins(dp(2), dp(4), dp(2), dp(4)) }
                    setOnClickListener { action() }
                })
            }
        })
    }

    // ---------- Auth ----------
    private fun showLogin() {
        clear(); content.addView(title("Welcome back"))
        content.addView(text("Sign in to your booking queue. Missed calls become scored, bookable leads."))
        val (emailL, email) = field("Email", InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS)
        val (passL, pass) = field("Password", InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD)
        content.addView(emailL); content.addView(passL)
        content.addView(button("Sign in") {
            val e = email.text.toString().trim(); val p = pass.text.toString()
            if (!LeadRules.validEmail(e) || p.isEmpty()) { toast("Enter your email and password."); return@button }
            loading("Signing in…")
            api.post("/api/signin", JSONObject().put("email", e).put("password", p)) { r ->
                r.onSuccess { api.get("/api/me") { me -> user = me.getOrNull()?.optJSONObject("user"); showDashboard() } }
                 .onFailure { fail(it); showLogin() }
            }
        })
        content.addView(button("Create account", false) { showSignup() })
        content.addView(button("Forgot password", false) { showForgot() })
        content.addView(signatureText(28f, Color.rgb(11,31,58)))
        content.addView(developerCredit(Color.rgb(71,85,105)))
        content.addView(text("Structured around IT Planning, Solution Delivery, IT Operations, Security & Resilience and Continual Improvement.", 13f, Color.GRAY))
    }

    private fun showSignup() {
        clear(); content.addView(title("Create your account"))
        val (nameL, name) = field("Your name")
        val (emailL, email) = field("Email", InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS)
        val (passL, pass) = field("Password (10+ characters)", InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD)
        listOf(nameL, emailL, passL).forEach { content.addView(it) }
        content.addView(button("Create account") {
            val n = name.text.toString().trim(); val e = email.text.toString().trim(); val p = pass.text.toString()
            if (n.isEmpty() || !LeadRules.validEmail(e) || !LeadRules.validPassword(p)) {
                toast("Enter name, valid email and a password of 10+ characters."); return@button }
            loading("Creating account…")
            api.post("/api/signup", JSONObject().put("name", n).put("email", e).put("password", p)) { r ->
                r.onSuccess { toast(it.optString("message", "Account created.")); showVerify(e) }
                 .onFailure { fail(it); showSignup() }
            }
        })
        content.addView(button("Back to sign in", false) { showLogin() })
    }

    private fun showVerify(email: String) {
        clear(); content.addView(title("Verify your email"))
        content.addView(text("Enter the 6-digit code emailed to $email."))
        val (codeL, code) = field("Verification code", InputType.TYPE_CLASS_NUMBER)
        content.addView(codeL)
        content.addView(button("Verify") {
            api.post("/api/verify", JSONObject().put("email", email).put("code", code.text.toString().trim())) { r ->
                r.onSuccess { toast(it.optString("message")); api.get("/api/me") { me ->
                    user = me.getOrNull()?.optJSONObject("user"); if (user != null) showDashboard() else showLogin() } }
                 .onFailure { fail(it) }
            }
        })
        content.addView(button("Continue to sign in", false) { showLogin() })
    }

    private fun showForgot() {
        clear(); content.addView(title("Reset password"))
        val (emailL, email) = field("Registered email", InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS)
        val (codeL, code) = field("Reset code (from email)", InputType.TYPE_CLASS_NUMBER)
        val (passL, pass) = field("New password (10+ characters)", InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD)
        listOf(emailL, codeL, passL).forEach { content.addView(it) }
        content.addView(button("Email me a reset code", false) {
            api.post("/api/forgot", JSONObject().put("email", email.text.toString().trim())) { r ->
                r.onSuccess { toast(it.optString("message")) }.onFailure { fail(it) } }
        })
        content.addView(button("Reset password") {
            if (!LeadRules.validPassword(pass.text.toString())) { toast("Password must be 10+ characters."); return@button }
            api.post("/api/reset", JSONObject().put("email", email.text.toString().trim())
                .put("code", code.text.toString().trim()).put("password", pass.text.toString())) { r ->
                r.onSuccess { toast(it.optString("message")); showLogin() }.onFailure { fail(it) } }
        })
        content.addView(button("Back to sign in", false) { showLogin() })
    }

    // ---------- Dashboard ----------
    private fun showDashboard() {
        clear(); nav()
        content.addView(title("Hello, ${user?.optString("name")?.ifBlank { "there" } ?: "there"}"))
        content.addView(text("Your missed calls, scored hottest-first and ready to book."))
        loadingStats()
    }
    private fun loadingStats() {
        val holder = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        content.addView(holder); holder.addView(text("Loading your numbers…"))
        api.get("/api/stats") { r ->
            holder.removeAllViews()
            r.onSuccess { s ->
                holder.addView(card {
                    addView(text("Booking queue", 18f, Color.rgb(11,31,58), true))
                    addView(text("Leads: ${s.optInt("leads")}   •   Hot: ${s.optInt("hot_leads")}   •   Booked/Won: ${s.optInt("booked")}"))
                    addView(text("Businesses using TradeDesk: ${s.optInt("businesses")}", 13f, Color.GRAY))
                })
                holder.addView(button("Open booking queue") { showLeads() })
                holder.addView(button("Add a missed-call lead", false) { showAddLead() })
            }.onFailure { holder.addView(text(it.message ?: "Could not load.")); holder.addView(button("Retry") { showDashboard() }) }
        }
        api.get("/api/notes") { r ->
            val notes = r.getOrNull()?.optJSONArray("notes") ?: return@get
            if (notes.length() == 0) return@get
            content.addView(card {
                addView(text("Notifications", 18f, Color.rgb(11,31,58), true))
                for (i in 0 until minOf(5, notes.length())) {
                    val n = notes.getJSONObject(i)
                    addView(text("• ${n.optString("title")} — ${n.optString("body")}", 14f))
                }
            })
        }
    }

    // ---------- Leads ----------
    private fun showLeads() {
        clear(); nav(); content.addView(title("Booking queue"))
        content.addView(text("Hottest leads first. Tap a lead to reply or update its status."))
        val holder = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        content.addView(holder); holder.addView(text("Loading leads…"))
        api.get("/api/leads") { r ->
            holder.removeAllViews()
            r.onSuccess { json ->
                val arr = json.optJSONArray("leads")
                if (arr == null || arr.length() == 0) {
                    holder.addView(card { addView(text("No leads yet. Add your first missed call.")) })
                    holder.addView(button("Add lead") { showAddLead() }); return@onSuccess
                }
                for (i in 0 until arr.length()) {
                    val lead = Lead.fromJson(arr.getJSONObject(i))
                    holder.addView(card {
                        addView(text("${lead.band} ${lead.score}/100 • ${lead.status}", 17f,
                            if (lead.band == "Hot") Color.rgb(194,65,12) else Color.rgb(11,31,58), true))
                        addView(text("${lead.trade} — ${lead.job}"))
                        addView(text("${lead.channel} • ${lead.urgency} • ${lead.preferredTime}", 13f, Color.GRAY))
                        if (lead.customerName.isNotBlank()) addView(text(lead.customerName, 14f))
                        addView(button("Open lead", false) { showLead(lead) })
                    })
                }
            }.onFailure { holder.addView(text(it.message ?: "Could not load leads.")) }
        }
    }

    private fun showLead(lead: Lead) {
        clear(); nav(); content.addView(title("Lead #${lead.id}"))
        content.addView(card {
            addView(text("${lead.band} ${lead.score}/100 • ${lead.status}", 18f, Color.rgb(11,31,58), true))
            addView(text("${lead.trade} — ${lead.job}"))
            addView(text("${lead.channel} • ${lead.urgency} • ${lead.preferredTime}", 14f, Color.GRAY))
            if (lead.customerName.isNotBlank()) addView(text("Customer: ${lead.customerName}"))
            if (lead.customerPhone.isNotBlank()) addView(text("Phone: ${lead.customerPhone}"))
            if (lead.customerEmail.isNotBlank()) addView(text("Email: ${lead.customerEmail}"))
            addView(text("Reply draft", 16f, Color.rgb(11,31,58), true))
            addView(text(lead.replyDraft))
            if (lead.messageStatus.isNotBlank()) addView(text("Message: ${lead.messageStatus}", 13f, Color.GRAY))
        })
        if (!lead.isTerminal) {
            content.addView(text("Send reply", 17f, Color.rgb(11,31,58), true))
            listOf("sms" to "Send SMS reply", "whatsapp" to "Send WhatsApp reply", "email" to "Send email reply")
                .forEach { (channel, label) ->
                    content.addView(button(label, false) {
                        api.post("/api/leads/send", JSONObject().put("lead_id", lead.id).put("channel", channel)) { r ->
                            r.onSuccess { toast(it.optString("message")); showLeads() }.onFailure { fail(it) } }
                    })
                }
            content.addView(text("Update status", 17f, Color.rgb(11,31,58), true))
            LeadRules.nextStatuses(lead.status).forEach { status ->
                content.addView(button("Mark $status", status == "Booked") {
                    api.post("/api/leads/status", JSONObject().put("lead_id", lead.id).put("status", status)) { r ->
                        r.onSuccess { toast(it.optString("message")); showLeads() }.onFailure { fail(it) } }
                })
            }
        } else content.addView(text("This lead is ${lead.status} and cannot change status."))
        content.addView(button("Back to queue", false) { showLeads() })
    }

    private fun showAddLead() {
        clear(); nav(); content.addView(title("Add missed-call lead"))
        content.addView(text("Trade")); val trade = spinner(LeadRules.trades); content.addView(trade)
        content.addView(text("Channel")); val channel = spinner(LeadRules.channels); content.addView(channel)
        val (jobL, job) = field("Job description (no phone/bank details)")
        val (timeL, time) = field("Preferred time, e.g. Today after 5pm")
        content.addView(jobL)
        content.addView(text("Urgency")); val urgency = spinner(LeadRules.urgencies); content.addView(urgency)
        content.addView(timeL)
        val (nameL, custName) = field("Customer name")
        val (phoneL, custPhone) = field("Customer phone", InputType.TYPE_CLASS_PHONE)
        val (emailL, custEmail) = field("Customer email", InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS)
        listOf(nameL, phoneL, emailL).forEach { content.addView(it) }
        val consent = CheckBox(this).apply { text = "Customer consented to be contacted"; textSize = 15f }
        content.addView(consent)
        val preview = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        fun payload() = JSONObject()
            .put("trade", trade.selectedItem.toString()).put("channel", channel.selectedItem.toString())
            .put("job", job.text.toString().trim()).put("urgency", urgency.selectedItem.toString())
            .put("preferred_time", time.text.toString().trim())
            .put("customer_name", custName.text.toString().trim())
            .put("customer_phone", custPhone.text.toString().trim())
            .put("customer_email", custEmail.text.toString().trim())
            .put("consent", consent.isChecked)
        content.addView(button("Preview score and reply", false) {
            if (job.text.toString().isBlank()) { toast("Describe the job."); return@button }
            api.post("/api/lead-assess", payload()) { r ->
                preview.removeAllViews()
                r.onSuccess { val a = it.optJSONObject("result") ?: JSONObject()
                    preview.addView(card {
                        addView(text("${a.optString("band")} ${a.optInt("score")}/100", 18f, Color.rgb(194,65,12), true))
                        addView(text(a.optString("reply_draft")))
                    }) }.onFailure { fail(it) }
            }
        })
        content.addView(preview)
        content.addView(button("Save to booking queue") {
            if (job.text.toString().isBlank()) { toast("Describe the job."); return@button }
            if (!consent.isChecked) { toast("Confirm the customer consented to be contacted."); return@button }
            api.post("/api/leads", payload()) { r ->
                r.onSuccess { toast(it.optString("message")); showLeads() }.onFailure { fail(it) } }
        })
    }

    // ---------- Tools ----------
    private fun showTools() {
        clear(); nav(); content.addView(title("Tools"))
        content.addView(card {
            addView(text("Revenue at risk calculator", 18f, Color.rgb(11,31,58), true))
            addView(text("Estimate only — stores nothing.", 13f, Color.GRAY))
        })
        val (missedL, missed) = field("Missed calls per week", InputType.TYPE_CLASS_NUMBER)
        val (valueL, value) = field("Average job value (£)", InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_FLAG_DECIMAL)
        val (convL, conv) = field("Conversion %", InputType.TYPE_CLASS_NUMBER)
        listOf(missedL, valueL, convL).forEach { content.addView(it) }
        val result = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        content.addView(button("Calculate") {
            api.post("/api/revenue", JSONObject()
                .put("missed_per_week", missed.text.toString().toDoubleOrNull() ?: 0.0)
                .put("avg_job_value", value.text.toString().toDoubleOrNull() ?: 0.0)
                .put("conversion_pct", conv.text.toString().toDoubleOrNull() ?: 0.0)) { r ->
                result.removeAllViews()
                r.onSuccess { val a = it.optJSONObject("result") ?: JSONObject()
                    result.addView(card { addView(text(a.toString(2).replace("{","").replace("}","").replace("\"",""), 14f)) })
                }.onFailure { fail(it) }
            }
        })
        content.addView(result)
        content.addView(card {
            addView(text("Trades assistant", 18f, Color.rgb(11,31,58), true))
            addView(text("Ask about bookings, emergencies or using TradeDesk. Never share passwords or codes.", 13f, Color.GRAY))
        })
        val (qL, q) = field("Your question"); content.addView(qL)
        val answer = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        content.addView(button("Ask assistant", false) {
            if (q.text.toString().isBlank()) { toast("Type a question."); return@button }
            api.post("/api/chat", JSONObject().put("message", q.text.toString().trim())) { r ->
                answer.removeAllViews()
                r.onSuccess { answer.addView(card { addView(text(it.optString("answer"))) }) }
                 .onFailure { fail(it) }
            }
        })
        content.addView(answer)
    }

    // ---------- Settings ----------
    private fun showSettings() {
        clear(); nav(); content.addView(title("Settings"))
        val holder = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        content.addView(holder); holder.addView(text("Loading integrations…"))
        api.get("/api/integrations") { r ->
            holder.removeAllViews()
            r.onFailure { holder.addView(text(it.message ?: "Could not load settings.")) }
             .onSuccess { json ->
                val s = json.optJSONObject("settings") ?: JSONObject()
                val i = json.optJSONObject("integrations") ?: JSONObject()
                holder.addView(card {
                    addView(text("Messaging status", 18f, Color.rgb(11,31,58), true))
                    addView(text("Email: ${if (i.optBoolean("email")) "configured" else "not configured"}"))
                    addView(text("SMS: ${if (i.optBoolean("sms")) "configured" else "not configured — replies queue honestly"}"))
                    addView(text("WhatsApp: ${if (i.optBoolean("whatsapp")) "configured" else "not configured"}"))
                    addView(text("Database: ${i.optString("database", "configured")}", 13f, Color.GRAY))
                })
                val (bizL, biz) = field("Business name"); biz.setText(s.optString("business_name"))
                val (phoneL, phone) = field("Business phone (UK/international)", InputType.TYPE_CLASS_PHONE)
                phone.setText(s.optString("business_phone"))
                holder.addView(bizL); holder.addView(phoneL)
                val auto = CheckBox(this).apply { text = "Auto-reply on missed call / message"; isChecked = s.optBoolean("auto_reply"); textSize = 15f }
                holder.addView(auto)
                holder.addView(button("Save settings") {
                    api.post("/api/settings", JSONObject().put("business_name", biz.text.toString().trim())
                        .put("business_phone", phone.text.toString().trim()).put("auto_reply", auto.isChecked)) { res ->
                        res.onSuccess { toast(it.optString("message")) }.onFailure { fail(it) } }
                })
                holder.addView(button("Create / rotate missed-call API key", false) {
                    api.post("/api/settings/api-key", JSONObject()) { res ->
                        res.onSuccess {
                            AlertDialog.Builder(this).setTitle("Copy your API key now")
                                .setMessage(it.optString("api_key") + "\n\nShown only once. Use it as the X-TradeDesk-Key header for missed-call webhooks.")
                                .setPositiveButton("Done", null).show()
                        }.onFailure { fail(it) }
                    }
                })
             }
        }
        content.addView(button("Privacy policy", false) {
            startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(BuildConfig.API_BASE_URL + "/privacy"))) })
        content.addView(button("Sign out", false) {
            api.post("/api/signout", JSONObject()) { user = null; showLogin() } })
        content.addView(signatureText(28f, Color.rgb(11,31,58)))
        content.addView(developerCredit(Color.rgb(71,85,105)))
        content.addView(text("${Branding.COPYRIGHT} • ${Branding.APP_NAME} ${Branding.VERSION_LABEL}", 12f, Color.GRAY)
            .apply { gravity = Gravity.CENTER })
    }
}
