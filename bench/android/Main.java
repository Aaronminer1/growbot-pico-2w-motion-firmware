package lab.q9.walk;
import android.app.*;
import android.content.*;
import android.widget.*;
public class Main extends Activity{
 public void onCreate(android.os.Bundle b){
 super.onCreate(b);
 Button halt=new Button(this);
 halt.setText("Stop Q9 walk test");
 halt.setOnClickListener(v->{startService(new Intent(this,Runner.class).setAction("STOP"));finish();});
 setContentView(halt);
 }
}