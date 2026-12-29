package com.farisjaved.tradedesk

import android.app.Application

class TradeDeskApp : Application() {
    lateinit var api: ApiClient private set
    lateinit var session: SessionStore private set
    override fun onCreate() {
        super.onCreate()
        session = SessionStore(this)
        api = ApiClient(session)
    }
}
