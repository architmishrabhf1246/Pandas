from flask import Flask, request, jsonify, render_template_string, redirect, url_for, session
import time

app = Flask(__name__)
app.secret_key = 'super-secret-key'

# Game state stored in session
class GameState:
    def __init__(self):
        self.player_name = ""
        self.current_location = "police_station"
        self.score = 100
        self.hints_used = 0

def get_state():
    if 'game' not in session:
        session['game'] = GameState().__dict__
    state = GameState()
    state.__dict__.update(session['game'])
    return state

def save_state(state):
    session['game'] = state.__dict__

# Static game data
locations = {
    "police_station": {"description":"Dimly lit police station with scattered reports.",
                       "evidence":"The Suspect used the composition of.",
                       "puzzle":"ammonia"
                       },
    "crime_scene":    {"description":"Warehouse with broken glass and footprints.",
                       "evidence":"The suspect's clothes colour was during crime.",
                       "puzzle":"greencl"
                       },
    "suspect_house":  {"description":"Apartment full of computer gear and notes.",
                       "evidence":"The Victim died due to overdose of.",
                       "puzzle":"Hydrogen"
                       },
    "digital_cafe":   {"description":"Cybercafe showing suspicious network logs.",
                       "evidence":"The Back statment of Suspect showing his income becoming.",
                       "puzzle":"Kinetic"
                       }
}
puzzles = {
    "ammonia":{ "description":"Which of the following is used in preparation of ammonia by the Haber process?",
                        "hint":"Recall the reactants in the Haber process for synthesizing ammonia.",
                        "solution":"Nitrogen and Hydrogen"
              },
    "greencl":  {"description":"Which of the following is responsible for the green color of plants?",
                    "hint":"Hint: It's a pigment involved in photosynthesis.",
                    "solution":"Chlorophyll"
                    },
    "Hydrogen":{"description":"When an aqueous solution of sodium chloride is electrolyzed, the substance produced at the cathode is?",
                      "hint":"Electrolysis of NaCl solution produces a gas at the cathode.",
                      "solution":"Hydrogen gas"
                    },
    "Kinetic": {"description":"An object of mass is moving with velocity.If the velocity of the object is doubledd,what will happen to its kinetic energy?",
                         "hint":"Kinetic energy is proportional to the square of velocity.",
                         "solution":"it becomes four times its original value"
                         }
}

PAGE_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Code Detective Mystery</title>
<style>
  body{background:#2c3e50;color:#ecf0f1;font-family:sans-serif;margin:0;padding:0}
  .container{max-width:600px;margin:50px auto;background:#34495e;padding:20px;border-radius:8px}
  header{background:#1abc9c;padding:20px;text-align:center;border-radius:8px 8px 0 0}
  header h1{margin:0;font-size:1.8em}
  .hidden{display:none}
  input,select,button,textarea{width:100%;margin-top:10px;padding:12px;border:none;border-radius:4px;font-size:1em}
  input,select,textarea{background:#ecf0f1;color:#2c3e50}
  button{background:#e74c3c;color:#fff;cursor:pointer;transition:background .3s}
  button:hover{background:#c0392b}
  #actions{display:flex;gap:10px;margin-top:20px}
  #actions select{flex:2}#actions button{flex:1}
  #output{background:#ecf0f1;color:#2c3e50;padding:12px;border-radius:4px;min-height:60px;margin-top:20px}
</style>
</head>
<body>
<div class="container">
  <header><h1>🔍 Code Detective Mystery</h1></header>
  <main>
    <div id="intro" {% if logged_in %}class="hidden"{% endif %}>
      <form method="post" action="/login">
        <input type="text" name="username" placeholder="Username" required>
        <input type="password" name="password" placeholder="Password" required>
        <button type="submit">🔑 Login</button>
      </form>
    </div>
    <div id="game" {% if not logged_in %}class="hidden"{% endif %}>
      <div id="start" {% if started %}class="hidden"{% endif %}>
        <form id="startForm">
          <input type="text" id="name" placeholder="Enter your detective name" required>
          <button type="submit">🕵️ Start</button>
        </form>
      </div>
      <div id="status" class="hidden">
        <p><strong>Detective:</strong> <span id="player"></span></p>
        <p><strong>Location:</strong> <span id="location"></span></p>
        <p><strong>Score:</strong> <span id="score"></span></p>
        <button id="hintBtn">💡 Hint (-10)</button>
        <div id="actions">
          <select id="locSelect"></select>
          <button id="moveBtn">🚶 Move</button>
          <button id="puzzleBtn">🧩 Puzzle</button>
        </div>
        <div id="output"></div>
        <div id="answerSection" class="hidden">
          <textarea id="answerInput" placeholder="Type your answer here"></textarea>
          <button id="answerBtn">✅ Answer</button>
        </div>
        <button onclick="location.href='/logout'">🚪 Logout</button>
      </div>
    </div>
  </main>
</div>
<script>
{% if logged_in %}
const startForm=document.getElementById('startForm'),
      startDiv=document.getElementById('start'),
      statusDiv=document.getElementById('status'),
      playerSpan=document.getElementById('player'),
      locationSpan=document.getElementById('location'),
      scoreSpan=document.getElementById('score'),
      locSelect=document.getElementById('locSelect'),
      outputDiv=document.getElementById('output'),
      hintBtn=document.getElementById('hintBtn'),
      moveBtn=document.getElementById('moveBtn'),
      puzzleBtn=document.getElementById('puzzleBtn'),
      answerSection=document.getElementById('answerSection'),
      answerInput=document.getElementById('answerInput'),
      answerBtn=document.getElementById('answerBtn');

startForm.onsubmit=e=>{
  e.preventDefault();
  fetch('/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:document.getElementById('name').value})})
    .then(()=>{startDiv.classList.add('hidden');statusDiv.classList.remove('hidden');loadStatus();});
};

function loadStatus(){
  fetch('/status').then(r=>r.json()).then(d=>{
    playerSpan.textContent=d.player;
    scoreSpan.textContent=d.score;
    locationSpan.textContent=d.location.replace('_',' ');
    fetch('/locations').then(r=>r.json()).then(loc=>{
      locSelect.innerHTML='';Object.keys(loc).forEach(l=>{const o=document.createElement('option');o.value=l;o.text=l.replace('_',' ');locSelect.add(o);});
    });
  });
}

moveBtn.onclick=()=>{
  fetch('/move',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({location:locSelect.value})})
    .then(r=>r.json()).then(d=>{outputDiv.textContent=d.description;answerSection.classList.add('hidden');loadStatus();});
};

puzzleBtn.onclick=()=>{
  fetch('/puzzle').then(r=>r.json()).then(d=>{
    outputDiv.textContent=d.description||d.error;
    if(!d.error){answerSection.classList.remove('hidden');}
  });
};

hintBtn.onclick=()=>{
  fetch('/hint').then(r=>r.json()).then(d=>{outputDiv.textContent=d.hint||d.error;if(d.score!==undefined)scoreSpan.textContent=d.score;});
};

answerBtn.onclick=()=>{
  fetch('/answer',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({answer:answerInput.value})})
    .then(r=>r.json()).then(d=>{
      outputDiv.textContent=d.result;
      scoreSpan.textContent=d.score;
      answerSection.classList.add('hidden');
    });
};
{% endif %}
</script>
</body>
</html>
'''

@app.route('/')
def index():
    logged_in = 'user' in session
    return render_template_string(PAGE_HTML, logged_in=logged_in, started=False)

@app.route('/login', methods=['POST'])
def login():
    user,pwd = request.form['username'],request.form['password']
    if user=='Test' and pwd=='1234':
        session['user']=user
        return redirect(url_for('index'))
    return "Invalid credentials",401

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/start', methods=['POST'])
def start():
    state = get_state()
    data = request.json
    state.__init__()
    state.player_name = data.get('name','Detective')
    save_state(state)
    return jsonify(success=True)

@app.route('/status')
def status():
    state = get_state()
    return jsonify(player=state.player_name,location=state.current_location,score=state.score)

@app.route('/locations')
def get_locations():
    return jsonify(locations)

@app.route('/move', methods=['POST'])
def move():
    state = get_state()
    loc = request.json.get('location')
    if loc in locations:
        state.current_location=loc
        save_state(state)
        return jsonify(description=locations[loc]['description'])
    return jsonify(error='Invalid location')

@app.route('/puzzle')
def puzzle():
    state=get_state()
    pkey = locations[state.current_location]['puzzle']
    if not pkey: return jsonify(error='No puzzle')
    return jsonify(description=puzzles[pkey]['description'])

@app.route('/hint')
def hint():
    state=get_state()
    pkey = locations[state.current_location]['puzzle']
    if not pkey: return jsonify(error='No puzzle')
    if state.score<10: return jsonify(error='Not enough points')
    state.score-=10;state.hints_used+=1;save_state(state)
    return jsonify(hint=puzzles[pkey]['hint'],score=state.score)

@app.route('/answer', methods=['POST'])
def answer():
    state=get_state()
    pkey = locations[state.current_location]['puzzle']
    if not pkey: return jsonify(result='No active puzzle',score=state.score)
    user_ans = request.json.get('answer','').strip().upper()
    correct = puzzles[pkey]['solution'].upper()
    if user_ans==correct:
        state.score+=10; result="✅ Correct!"
    else:
        state.score-=5;  result=f"❌ Wrong. Correct answer: {correct}"
    save_state(state)
    return jsonify(result=result,score=state.score)

if __name__=='__main__':
    from flask import session
    app.run(host='0.0.0.0',port=5000,debug=True)
