package com.example.online
import android.os.SystemClock
import androidx.activity.ComponentActivity
import androidx.lifecycle.Lifecycle
import com.example.R
import com.google.android.gms.ads.AdError
import com.google.android.gms.ads.AdRequest
import com.google.android.gms.ads.FullScreenContentCallback
import com.google.android.gms.ads.LoadAdError
import com.google.android.gms.ads.MobileAds
import com.google.android.gms.ads.interstitial.InterstitialAd
import com.google.android.gms.ads.interstitial.InterstitialAdLoadCallback
import com.google.android.ump.ConsentRequestParameters
import com.google.android.ump.UserMessagingPlatform
import java.lang.ref.WeakReference

object GoalAds{
    private var host:WeakReference<ComponentActivity>?=null
    private var ready:InterstitialAd?=null
    private var loading=false
    private var initialized=false
    private var showing=false
    private var loadedAt=0L
    fun attach(activity:ComponentActivity){
        host=WeakReference(activity)
        val consent=UserMessagingPlatform.getConsentInformation(activity)
        consent.requestConsentInfoUpdate(activity,ConsentRequestParameters.Builder().build(),{
            UserMessagingPlatform.loadAndShowConsentFormIfRequired(activity){if(consent.canRequestAds())initialize(activity)}
        },{if(consent.canRequestAds())initialize(activity)})
    }
    private fun initialize(activity:ComponentActivity){
        if(initialized){load();return}
        initialized=true;MobileAds.initialize(activity.applicationContext){activity.runOnUiThread{load()}}
    }
    private fun load(){
        val activity=host?.get()?:return
        if(!initialized||loading||ready!=null||!UserMessagingPlatform.getConsentInformation(activity).canRequestAds())return
        loading=true
        InterstitialAd.load(activity.applicationContext,activity.getString(R.string.hunter_ad_unit),AdRequest.Builder().build(),object:InterstitialAdLoadCallback(){
            override fun onAdLoaded(ad:InterstitialAd){loading=false;ready=ad;loadedAt=SystemClock.elapsedRealtime()}
            override fun onAdFailedToLoad(error:LoadAdError){loading=false;ready=null}
        })
    }
    fun privacyOptions(activity:ComponentActivity){
        UserMessagingPlatform.showPrivacyOptionsForm(activity){ready=null;if(UserMessagingPlatform.getConsentInformation(activity).canRequestAds())initialize(activity)}
    }
    fun onNewGoalSaved(){
        val activity=host?.get()?:return
        activity.runOnUiThread {
            if(!UserMessagingPlatform.getConsentInformation(activity).canRequestAds()){ready=null;return@runOnUiThread}
            val prefs=activity.getSharedPreferences("hunter_ad_limits",0)
            val count=prefs.getInt("goals_since_ad",0)+1
            prefs.edit().putInt("goals_since_ad",count).apply()
            val now=SystemClock.elapsedRealtime()
            if(now-loadedAt>3600000L)ready=null
            val ad=ready
            val wall=System.currentTimeMillis()
            val last=prefs.getLong("last_ad",0L)
            if(showing||activity.lifecycle.currentState!=Lifecycle.State.RESUMED||ad==null||
                (last>0L&&(wall-last<180000L||count<2))){load();return@runOnUiThread}
            ready=null;showing=true
            prefs.edit().putLong("last_ad",wall).putInt("goals_since_ad",0).apply()
            ad.fullScreenContentCallback=object:FullScreenContentCallback(){
                override fun onAdDismissedFullScreenContent(){showing=false;load()}
                override fun onAdFailedToShowFullScreenContent(error:AdError){showing=false;load()}
            }
            ad.show(activity)
        }
    }
}
