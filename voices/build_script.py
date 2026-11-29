"""Builds script.json: every line Rex and Nina can say.
Edit the LINES below, then run:  python3 voices/build_script.py
Groups with several variants use ids like  welcome.1, welcome.2 ... and the game picks one at random."""
import json, os

R, N = 'rex', 'nina'
LINES = {
 'welcome': (R, ["Good evening, and welcome to Letters and Numbers! I'm Rex, and keeping me in check with the sums, as ever, is the lovely Nina!",
                 "Hello hello, and welcome to Letters and Numbers! I'm Rex Holloway, and joining me on the numbers tonight, it's Nina!",
                 "Welcome, welcome, welcome! It's Letters and Numbers. I'm Rex, Nina's here, and the clock is itching to get going."]),
 'nina_hello': (N, ['Hello, Rex. Good evening, everyone.', 'Evening, Rex. Shall we begin?', 'Hello there. Lovely to see you all.']),
 'opp_easy': (R, ["Tonight you're up against Rookie Rob! He's keen, I'll give him that!", "Your opponent tonight is Rookie Rob! Go easy on him. Or don't!"]),
 'opp_medium': (R, ["Tonight's challenger is Clever Clara! She's sharp, so stay on your toes!", "You're facing Clever Clara tonight! She doesn't miss a thing!"]),
 'opp_hard': (R, ["Brace yourself! Tonight you're up against Professor Pip, and he's never lost sleep over a nine letter word!", "It's Professor Pip tonight! Good luck. You're going to need it!"]),
 'opp_friend': (R, ["Two players tonight, sharing one screen! No peeking, and may the best brain win!", "A head to head tonight! Play nicely, you two."]),
 'practice_l': (R, ["Letters practice it is! Let's warm up those brain cells!"]),
 'practice_n': (N, ['Numbers practice. Just you and me, then.']),
 'practice_c': (R, ["Conundrum practice! Let's see how quick you are!"]),
 'letters_start': (R, ["Let's have a letters round! Vowel or consonant?", "Letters round! Over to you for the selection!", "Here we go, another letters round! Let's have your choices!", "Letters time! Pick your nine!"]),
 'clock_30': (R, ["Thirty seconds on the clock, starting... now!", "And your thirty seconds start... now!"]),
 'clock_45': (R, ["Forty five seconds on the clock, starting... now!", "And your forty five seconds start... now!"]),
 'clock_60': (R, ["A full minute on the clock, starting... now!", "And your sixty seconds start... now!"]),
 'grace': (R, ["Time's up! Seven seconds to lock it in.", "That's the clock! Quick, lock in your answer."]),
 'l_none': (R, ["No word at all? Never mind, plenty more rounds to come.", "Nothing this time. The letters weren't kind."]),
 'l_invalid': (R, ["Oh dear! I'm afraid that one doesn't count.", "Sorry, the dictionary says no."]),
 'l_short': (R, ["A short one, but points are points.", "Small, but perfectly formed."]),
 'l_mid': (R, ["A respectable effort!", "Solid! Very solid!", "Ooh, nice word, that!"]),
 'l_good': (R, ["Ooh, that's a good one!", "Lovely word. Very nice indeed.", "Now that is impressive."]),
 'l_nine': (R, ["A nine letter word! Absolutely brilliant! Eighteen points!", "All nine letters! Take a bow!"]),
 'l_best': (R, ["And that's the best word on the board! You can't do better than that!", "Spot on! Nobody could have beaten that!"]),
 'r_win': (R, ["That round goes to you!", "You take that one!", "Points on the board for you."]),
 'r_lose': (R, ["Ooh, not this time! That round goes to your opponent.", "They pip you to it there!", "Your opponent takes that round!"]),
 'r_draw': (R, ["Honours even on that one!", "A tie! Points for both."]),
 'r_nobody': (R, ["Nobody scores on that one!"]),
 'r_p1': (R, ["That round goes to player one!", "Player one takes it!"]),
 'r_p2': (R, ["That round goes to player two!", "Player two takes it!"]),
 'handoff_n': (R, ["Time for numbers! Nina, over to you!", "Right, it's numbers time! Take it away, Nina!", "Let's do some sums. Nina?"]),
 'nina_takes': (N, ['Thank you, Rex. Now then. How many big ones would you like?', "Lovely. Big ones, little ones. What's it to be?", 'Thank you, Rex. So, how many from the top?']),
 'big_0': (N, ['Six little ones. How brave.']),
 'big_1': (N, ['One large, and five small.']),
 'big_2': (N, ['Two large, and four small. A classic.']),
 'big_3': (N, ['Three large, and three small.']),
 'big_4': (N, ['All four large ones. Feeling confident, are we?']),
 'target_intro': (N, ['And your target is.', 'Your target.']),
 'n_clock_30': (N, ['Thirty seconds. Take your time.', 'Your thirty seconds start now.']),
 'n_clock_45': (N, ['Forty five seconds. Take your time.', 'Your forty five seconds start now.']),
 'n_clock_60': (N, ['A full minute. Take your time.', 'Your sixty seconds start now.']),
 'n_grace': (N, ["Time's up. Seven seconds to lock it in.", "That's the clock. Lock in your answer."]),
 'n_exact': (N, ['Spot on. Ten points.', 'Perfect. Right on the target.', 'Exactly right. Very nice working.']),
 'n_close5': (N, ['So close. Seven points.', 'Just a whisker away. Seven points.']),
 'n_close10': (N, ['Not bad at all. Within ten, five points.']),
 'n_far': (N, ["A little too far this time, I'm afraid.", 'No points this time. Never mind.']),
 'n_none': (N, ["No answer? Don't worry. Sums aren't for everyone."]),
 'n_solve_yes': (N, ['And it could be done. Have a look at the working.', "It was possible. I've put the solution up for you."]),
 'n_solve_no': (N, ["And actually, that one couldn't be reached exactly. A tricky one."]),
 'nina_back': (N, ['Back to you, Rex.', "That's the numbers. Rex?"]),
 'rex_thanks': (R, ["Thank you, Nina!", "Cheers Nina, marvellous as ever!"]),
 'conundrum': (R, ["And now, fingers on buzzers. It's the conundrum!", "It all comes down to this. It's the conundrum!"]),
 'c_right': (R, ["Correct! Ten points!", "That's it! Well done!"]),
 'c_wrong': (R, ["Ooh, wrong I'm afraid.", "No, that's not it."]),
 'c_cpu': (R, ["Your opponent buzzes in, and gets it!", "Beaten to the buzzer!"]),
 'c_nobody': (R, ["Time's up, and nobody got it!"]),
 'f_win': (R, ["And that's the end of the game. You've won! Congratulations!", "You're tonight's champion! Brilliant stuff."]),
 'f_lose': (R, ["That's the end of the game, and I'm afraid your opponent has done it tonight. Better luck next time.", "Not your night, I'm afraid. Your opponent takes the game."]),
 'f_draw': (R, ["It's a draw! We can't separate you."]),
 'f_friend': (R, ["And that's the game! Well played, both of you."]),
 'goodbye': (R, ["From me, Rex, and from Nina, goodbye!", "That's all for now! Goodbye!"]),
 'nina_bye': (N, ['Goodnight.', 'See you next time.']),
}
LETTERS = dict(a='Ay.', b='Bee.', c='See.', d='Dee.', e='Ee.', f='Eff.', g='Gee.', h='Aitch.', i='Eye.', j='Jay.', k='Kay.', l='El.', m='Em.',
               n='En.', o='Oh.', p='Pee.', q='Queue.', r='Ar.', s='Ess.', t='Tee.', u='You.', v='Vee.', w='Double you.', x='Ex.', y='Why.', z='Zed.')
ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = 'x x twenty thirty forty fifty sixty seventy eighty ninety'.split()
def words(n):
    h, r = divmod(n, 100); out = []
    if h: out.append(ONES[h] + ' hundred')
    if r:
        t = ONES[r] if r < 20 else TENS[r // 10] + ('-' + ONES[r % 10] if r % 10 else '')
        out.append(('and ' if h else '') + t)
    return ' '.join(out)

script = {}
for g, (who, texts) in LINES.items():
    for i, t in enumerate(texts, 1):
        script[f'{g}.{i}' if len(texts) > 1 else g] = {'who': who, 'text': t}
for k, t in LETTERS.items():
    script[f'l_{k}'] = {'who': R, 'text': t}
for n in range(101, 1000):
    script[f't_{n}'] = {'who': N, 'text': words(n).capitalize() + '.'}
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, 'script.json'), 'w') as f:
    json.dump(script, f, indent=0, ensure_ascii=False)
print(len(script), 'lines')
