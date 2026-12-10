package com.dishii.soh;

import android.app.Activity;
import android.app.AlertDialog;
import android.os.Handler;
import android.os.Looper;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import java.io.*;
import java.lang.ref.WeakReference;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicBoolean;

/** Native Android dialog launched from Enhancements > Missing Link. Never restarts a playtest. */
final class MissingLinkHdDialog {
    private static final Handler UI = new Handler(Looper.getMainLooper());
    private static Job active;
    private static final class Job {
        final AtomicBoolean cancel=new AtomicBoolean();
        WeakReference<MissingLinkHdDialog> viewer=new WeakReference<>(null);
        volatile String stage="Preparing download";
        volatile int done,total; volatile long received,bytes;
        volatile boolean finished; volatile String error;
        void publish() { UI.post(() -> {MissingLinkHdDialog view=viewer.get();if(view!=null)view.render();}); }
    }
    private final Activity activity;
    private final Job job;
    private final AlertDialog dialog;
    private final TextView message;
    private final ProgressBar progress;
    private MissingLinkHdDialog(Activity activity,Job job) {
        this.activity=activity;this.job=job;
        int pad=(int)(20*activity.getResources().getDisplayMetrics().density);
        LinearLayout layout=new LinearLayout(activity);layout.setOrientation(LinearLayout.VERTICAL);layout.setPadding(pad,pad,pad,pad);
        message=new TextView(activity);layout.addView(message);
        progress=new ProgressBar(activity,null,android.R.attr.progressBarStyleHorizontal);progress.setMax(1000);layout.addView(progress);
        dialog=new AlertDialog.Builder(activity).setTitle("Missing Link HD textures").setView(layout)
            .setNegativeButton("Cancel",null).setCancelable(false).create();
        job.viewer=new WeakReference<>(this);
        dialog.setOnDismissListener(d -> {if(job.viewer.get()==this)job.viewer.clear();});
        dialog.show();dialog.getButton(AlertDialog.BUTTON_NEGATIVE).setOnClickListener(v -> {
            if(job.finished)dialog.dismiss();else {job.cancel.set(true);message.setText("Cancelling… Verified downloads will be kept for retry.");dialog.getButton(AlertDialog.BUTTON_NEGATIVE).setEnabled(false);}
        });
        render();
    }
    private void render() {
        if(activity.isFinishing() || activity.isDestroyed()){dialog.dismiss();return;}
        if(job.finished) {
            progress.setIndeterminate(false);progress.setProgress(job.error==null?1000:0);
            message.setText(job.error==null?
                "The compatibility pack is ready. Save your game, then close and reopen Unbound to load it. Your other graphics mods keep their priority.":job.error+
                "\n\nYour current graphics and saves have not changed. Verified downloads are kept so you can retry from Enhancements → Missing Link.");
            dialog.getButton(AlertDialog.BUTTON_NEGATIVE).setText("Done");dialog.getButton(AlertDialog.BUTTON_NEGATIVE).setEnabled(true);return;
        }
        if(job.cancel.get())return;
        boolean downloading=job.stage.equals("Downloading artwork");
        long current=downloading?job.received:job.done,max=downloading?job.bytes:job.total;
        progress.setIndeterminate(max<=0);if(max>0)progress.setProgress((int)Math.min(1000,current*1000/max));
        message.setText(job.stage+"\n"+(downloading?String.format(Locale.ROOT,"%.1f / %.1f MB · %d / %d images",job.received/1048576.0,job.bytes/1048576.0,job.done,job.total):job.done+" / "+job.total+" textures"));
    }
    static void show(Activity activity,File root,MissingLinkHd.Plan plan) {
        if(active!=null && !active.finished){new MissingLinkHdDialog(activity,active);return;}
        if(!MissingLinkHd.installed(root,plan).isEmpty()) {
            new AlertDialog.Builder(activity).setTitle("Missing Link HD textures")
                .setMessage("The compatibility pack is already installed and verified. It loads automatically when Unbound opens. Your other graphics mods keep their priority.")
                .setPositiveButton("Done",null).show();
            return;
        }
        new AlertDialog.Builder(activity).setTitle("Download Missing Link HD textures?")
            .setMessage(String.format(Locale.ROOT,
                "Download %.0f MB of artwork directly from GhostlyDark’s OoT Reloaded GitHub and build the compatibility pack on this device.\n\nWi-Fi is recommended. Allow up to %.0f MB of free space while building. Your existing graphics mods and saves will be preserved. No restart happens automatically.",
                plan.downloadBytes/1048576.0,Math.ceil(plan.requiredSpace/1048576.0)))
            .setNegativeButton("Cancel",null).setPositiveButton("Download",(d,w)->start(activity,root,plan)).show();
    }
    private static void start(Activity activity,File root,MissingLinkHd.Plan plan) {
        Job job=new Job();active=job;new MissingLinkHdDialog(activity,job);
        new Thread(() -> {
            try {
                MissingLinkHd.build(root,plan,job.cancel,(stage,done,total,received,bytes)->{
                    job.stage=stage;job.done=done;job.total=total;job.received=received;job.bytes=bytes;job.publish();
                },MissingLinkHd.HTTPS);
            } catch(MissingLinkHd.Cancelled e){job.error="Download cancelled.";}
              catch(IOException e){job.error="Couldn’t build the texture pack: "+e.getMessage();}
              catch(OutOfMemoryError e){job.error="Not enough memory to convert the artwork. Close other apps and retry.";}
              catch(RuntimeException e){android.util.Log.e("MissingLinkHd","Texture import failed",e);job.error="The texture import failed. Please retry.";}
            finally {job.finished=true;job.publish();}
        },"MissingLink-HD-import").start();
    }
    private MissingLinkHdDialog(){throw new AssertionError();}
}
