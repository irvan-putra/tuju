package com.vanipy.tuju;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;
import static org.robolectric.Shadows.shadowOf;

import android.Manifest;
import android.app.Application;
import android.content.pm.PackageManager;
import android.view.ViewGroup;
import android.webkit.GeolocationPermissions;
import android.webkit.WebSettings;
import android.webkit.WebView;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.Robolectric;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import org.robolectric.shadows.ShadowActivity;

/**
 * The screen itself: what the WebView is told to allow, and both sides of the location prompt the
 * rider meets when they switch GPS distance on.
 */
@RunWith(RobolectricTestRunner.class)
@Config(sdk = 34)
public class MainActivityTest {

  private static final class RecordingCallback implements GeolocationPermissions.Callback {
    private boolean called;
    private String origin;
    private Boolean allow;
    private Boolean retain;

    @Override
    public void invoke(String origin, boolean allow, boolean retain) {
      this.called = true;
      this.origin = origin;
      this.allow = allow;
      this.retain = retain;
    }
  }

  private static MainActivity build() {
    MainActivity activity = Robolectric.buildActivity(MainActivity.class).setup().get();
    return activity;
  }

  private static WebView webOf(MainActivity activity) {
    ViewGroup content = activity.findViewById(android.R.id.content);
    return (WebView) content.getChildAt(0);
  }

  private static void grantLocation(boolean fine, boolean coarse) {
    Application app = RuntimeEnvironment.getApplication();
    shadowOf(app)
        .grantPermissions(
            fine ? new String[] {Manifest.permission.ACCESS_FINE_LOCATION} : new String[0]);
    shadowOf(app)
        .grantPermissions(
            coarse ? new String[] {Manifest.permission.ACCESS_COARSE_LOCATION} : new String[0]);
  }

  @Test
  public void theMapLoadsWithScriptStorageAndPinchZoomOn() {
    MainActivity activity = build();
    WebView web = webOf(activity);
    WebSettings settings = web.getSettings();

    assertEquals("file:///android_asset/map.html", shadowOf(web).getLastLoadedUrl());
    assertTrue(settings.getJavaScriptEnabled());
    assertTrue(settings.getDomStorageEnabled());
    assertTrue(settings.supportZoom());
    assertTrue(settings.getBuiltInZoomControls());
    assertFalse(settings.getDisplayZoomControls());
    assertTrue(settings.getUseWideViewPort());
    assertTrue(settings.getLoadWithOverviewMode());
  }

  @Test
  public void aPromptForAPermissionWeAlreadyHaveIsAnsweredYesWithoutAskingAgain() {
    grantLocation(true, false);
    MainActivity activity = build();
    RecordingCallback callback = new RecordingCallback();

    activity.locationPrompt.onGeolocationPermissionsShowPrompt("file:///android_asset/", callback);

    assertTrue(callback.called);
    assertEquals("file:///android_asset/", callback.origin);
    assertEquals(Boolean.TRUE, callback.allow);
    assertEquals(Boolean.FALSE, callback.retain);
    assertNull(shadowOf(activity).getLastRequestedPermission());
  }

  @Test
  public void coarseLocationAloneIsEnoughToAnswerYes() {
    grantLocation(false, true);
    MainActivity activity = build();
    RecordingCallback callback = new RecordingCallback();

    activity.locationPrompt.onGeolocationPermissionsShowPrompt("file:///android_asset/", callback);

    assertEquals(Boolean.TRUE, callback.allow);
  }

  @Test
  public void aPromptWithNoPermissionAsksForBothAndHoldsTheCallback() {
    grantLocation(false, false);
    MainActivity activity = build();
    RecordingCallback callback = new RecordingCallback();

    activity.locationPrompt.onGeolocationPermissionsShowPrompt("file:///android_asset/", callback);

    assertFalse("the page is answered only once the rider decides", callback.called);
    ShadowActivity.PermissionsRequest request = shadowOf(activity).getLastRequestedPermission();
    assertNotNull(request);
    assertEquals(1, request.requestCode);
    assertTrue(
        String.join(",", request.requestedPermissions)
            .contains(Manifest.permission.ACCESS_FINE_LOCATION));
    assertTrue(
        String.join(",", request.requestedPermissions)
            .contains(Manifest.permission.ACCESS_COARSE_LOCATION));
  }

  @Test
  public void aGrantedResultAnswersTheHeldCallbackYes() {
    grantLocation(false, false);
    MainActivity activity = build();
    RecordingCallback callback = new RecordingCallback();
    activity.locationPrompt.onGeolocationPermissionsShowPrompt("file:///android_asset/", callback);

    activity.onRequestPermissionsResult(
        1,
        new String[] {Manifest.permission.ACCESS_FINE_LOCATION},
        new int[] {PackageManager.PERMISSION_DENIED, PackageManager.PERMISSION_GRANTED});

    assertTrue(callback.called);
    assertEquals(Boolean.TRUE, callback.allow);
    assertEquals("file:///android_asset/", callback.origin);
  }

  @Test
  public void aDeniedResultAnswersTheHeldCallbackNo() {
    grantLocation(false, false);
    MainActivity activity = build();
    RecordingCallback callback = new RecordingCallback();
    activity.locationPrompt.onGeolocationPermissionsShowPrompt("file:///android_asset/", callback);

    activity.onRequestPermissionsResult(
        1,
        new String[] {Manifest.permission.ACCESS_FINE_LOCATION},
        new int[] {PackageManager.PERMISSION_DENIED});

    assertTrue(callback.called);
    assertEquals(Boolean.FALSE, callback.allow);
  }

  @Test
  public void aResultForSomethingElseLeavesThePageWaiting() {
    grantLocation(false, false);
    MainActivity activity = build();
    RecordingCallback callback = new RecordingCallback();
    activity.locationPrompt.onGeolocationPermissionsShowPrompt("file:///android_asset/", callback);

    activity.onRequestPermissionsResult(
        99, new String[0], new int[] {PackageManager.PERMISSION_GRANTED});

    assertFalse(callback.called);
  }

  @Test
  public void aResultWithNothingWaitingIsIgnored() {
    grantLocation(false, false);
    MainActivity activity = build();

    // The system can deliver a result after the prompt was already answered; there is no callback
    // left to hold, and the screen must simply carry on.
    activity.onRequestPermissionsResult(
        1,
        new String[] {Manifest.permission.ACCESS_FINE_LOCATION},
        new int[] {PackageManager.PERMISSION_GRANTED});

    assertFalse(activity.isFinishing());
  }

  @Test
  public void backBeforeThePageExistsClosesTheScreen() {
    MainActivity activity = Robolectric.buildActivity(MainActivity.class).get();

    activity.onBackPressed();

    assertTrue(activity.isFinishing());
  }

  @Test
  public void backGoesBackInsideThePageWhenItCan() {
    MainActivity activity = build();
    WebView web = webOf(activity);
    shadowOf(web).setCanGoBack(true);

    activity.onBackPressed();

    assertFalse("the screen stays open", activity.isFinishing());
    assertEquals(1, shadowOf(web).getGoBackInvocations());
  }

  @Test
  public void backClosesTheScreenWhenThereIsNowhereLeftToGo() {
    MainActivity activity = build();
    shadowOf(webOf(activity)).setCanGoBack(false);

    activity.onBackPressed();

    assertTrue(activity.isFinishing());
  }
}
