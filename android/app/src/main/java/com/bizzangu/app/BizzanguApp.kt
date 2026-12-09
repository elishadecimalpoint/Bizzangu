package com.bizzangu.app

import android.app.Application
import com.bizzangu.app.data.Api
import com.bizzangu.app.data.Cart
import com.bizzangu.app.data.Settings

/** Holds the two API clients. The store and the operations platform keep separate sign-ins, like on the web. */
class BizzanguApp : Application() {
    override fun onCreate() {
        super.onCreate()
        Settings.init(this)
        Cart.init(this)
        store = Api(this, "store") { Settings.storeUrl }
        staff = Api(this, "staff") { Settings.appUrl }
    }

    companion object {
        lateinit var store: Api
            private set
        lateinit var staff: Api
            private set
    }
}
