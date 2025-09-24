from flask import Flask, request, jsonify, render_template_string, redirect, url_for, session
import time
# Specify the path to your HTML file
html_file_path = 'maths.html'

try:
  with open(html_file_path, 'r', encoding='utf-8') as f:
      PAGE_HTML = f.read()
      print("HTML content successfully loaded into a string variable.")
        # You can now work with the html_content string
        # For example, print the first 100 characters:
      print(PAGE_HTML[:100])
except FileNotFoundError:
      print(f"Error: The file '{html_file_path}' was not found.")
except Exception as e:
        print(f"An error occurred: {e}")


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
    "police_station": {"description":"Dimly lit police station with scattered reports.","evidence":None,"puzzle":None},
    "crime_scene":    {"description":"Warehouse with broken glass and footprints.","evidence":"fingerprints","puzzle":"debug_access_code"},
    "suspect_house":  {"description":"Apartment full of computer gear and notes.","evidence":"encrypted_message","puzzle":"decode_cipher"},
    "digital_cafe":   {"description":"Cybercafe showing suspicious network logs.","evidence":"network_logs","puzzle":"trace_ip_address"}
}
puzzles = {
    "debug_access_code":  {"description":"Fix code: change '=' to '==' and remove 'return' outside function.","hint":"Use '==' and place return inside function.","solution":"change = to == and remove return"},
    "decode_cipher":      {"description":"Decrypt Caesar cipher by shifting back 3.","hint":"Shift each letter 3 left.","solution":"THE MONEY IS HIDDEN IN THE BASEMENT"},
    "trace_ip_address":   {"description":"Find the IP address that appears twice.","hint":"Look for duplicate IP.","solution":"203.0.113.47"}
}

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
