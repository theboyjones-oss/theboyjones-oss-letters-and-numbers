"""Builds script.json: every line Rex and Nina can say.
Edit the LINES below, then run:  python3 voices/build_script.py
Groups with several variants use ids like  welcome.1, welcome.2 ... and the game picks one at random."""
import json, os

R, N = 'rex', 'nina'
LINES = {
 'welcome': (R, ["Good evening, and welcome to Tiles and Targets. I'm Rex, and keeping me in check with the sums, as always, it's the lovely Nina.", "Hello, hello, and welcome along to Tiles and Targets. I'm Rex Holloway, and with me on the numbers tonight, it's Nina.", "Well, welcome, welcome, welcome! It's Tiles and Targets. I'm Rex, Nina's here, and the clock's itching to get going.", "Evening, all! Welcome to Tiles and Targets. I'm Rex, Nina's on the numbers as ever, and we've got a cracker lined up.", "Good evening! It's Tiles and Targets, I'm Rex, and the lovely Nina's right here with me. Let's get going!"]),
 'nina_hello': (N, ['Hello, Rex. Evening, everyone.', 'Evening, Rex. Shall we get started?', 'Hello there. Lovely to see you all.', 'Hi, Rex. Ready when you are.', 'Evening, all. Pencils sharpened?']),
 'opp_easy': (R, ["Tonight, you're up against Rookie Rob. He's keen, I'll give him that.", "Your opponent tonight is Rookie Rob. Go easy on him... or don't."]),
 'opp_medium': (R, ["Tonight's challenger is Clever Clara. She's sharp, so stay on your toes.", "You're facing Clever Clara tonight, and she doesn't miss a thing."]),
 'opp_hard': (R, ["Brace yourself. Tonight, it's Professor Pip, and he's never lost sleep over a nine-letter word.", "It's Professor Pip tonight. Good luck... you're going to need it."]),
 'opp_friend': (R, ['Two players tonight, sharing one screen. No peeking, and may the best brain win.', 'Ooh, a head to head tonight. Play nicely, you two.']),
 'practice_l': (R, ["Letters practice it is. Let's warm up those brain cells."]),
 'practice_n': (N, ['Numbers practice. Just you and me, then.']),
 'practice_c': (R, ["Conundrum practice. Let's see how quick you are."]),
 'letters_start': (R, ["Right, let's have a letters round. Vowel, or consonant?", 'Letters round, then. Over to you for the selection.', "Here we go, another letters round. Let's have your choices.", 'Okay, letters time. Pick your nine.', "Letters, then. Make 'em good ones.", "Another letters round coming up. What'll it be?"]),
 'clock_30': (R, ['Thirty seconds on the clock... and off you go.', 'Your thirty seconds start... now.', 'Thirty seconds... starting now.']),
 'clock_45': (R, ['Forty-five seconds on the clock... and off you go.', 'Your forty-five seconds start... now.']),
 'clock_60': (R, ['A full minute on the clock... and off you go.', 'Your sixty seconds start... now.']),
 'clock_0': (R, ['No clock tonight... so sit back, and take as long as you like.', 'No clock this time. No rush at all... whenever you are ready.']),
 'clock_90': (R, ['Ninety seconds on the clock... no rush at all. Off you go.', 'A minute and a half... sit back, take your time. Off you go.']),
 'grace': (R, ["And that's time! You've got seven seconds to lock it in.", "That's the clock. Quick, lock in your answer.", "Clock's stopped! Seven seconds to get that word locked in."]),
 'l_none': (R, ['No word at all? Ah, never mind. Plenty more rounds to come.', "Nothing this time. The letters just weren't kind.", 'Oh, nothing doing there. Never mind.']),
 'l_invalid': (R, ["Oh dear. I'm afraid that one doesn't count.", 'Ooh, sorry. The dictionary says no.', "Ah, nice try, but that's not in the dictionary.", "Oh, so close, but I can't give you that one."]),
 'l_short': (R, ['A short one, but hey, points are points.', 'Small, but perfectly formed.', "Short and sweet. I'll take it.", 'Not a long one, but it counts.']),
 'l_mid': (R, ["That's a respectable effort.", 'Solid. Very solid.', 'Ooh, nice word, that.', 'Very tidy. Very tidy indeed.', "Good, good. That'll do nicely."]),
 'l_good': (R, ["Ooh, now that's a good one.", 'Lovely word. Very nice indeed.', 'Now that is impressive.', 'Oh, I like that one a lot.', 'Cracking word, that. Well found.']),
 'l_nine': (R, ['A nine-letter word! Absolutely brilliant. Eighteen points!', 'All nine letters! Take a bow!', 'Nine letters! The whole board! Phenomenal!']),
 'l_best': (R, ["And that's the best word on the board. You can't do better than that.", "Spot on. Nobody could've beaten that.", "You found the best word there is. Can't ask for more than that."]),
 'r_win': (R, ['So that round goes to you.', 'You take that one. Well done.', 'Points on the board for you.', "That one's yours.", 'And the points go your way.']),
 'r_lose': (R, ['Ah, not this time. That round goes to your opponent.', "Oh, they've pipped you to it there.", 'Your opponent takes that round.', 'Ooh, edged out there.', 'Not this time. They take it.']),
 'r_draw': (R, ['Honours even on that one.', "It's a tie. Points for both of you.", "Can't split you. Points all round."]),
 'r_nobody': (R, ['And nobody scores on that one.', "Nobody scores there, I'm afraid.", 'No points for anyone on that one.']),
 'r_p1': (R, ['That round goes to player one.', 'Player one takes it.']),
 'r_p2': (R, ['That round goes to player two.', 'Player two takes it.']),
 'handoff_n': (R, ['Time for some numbers. Nina, over to you.', "Right, it's numbers time. Take it away, Nina.", "Let's do some sums, shall we? Nina?", 'Numbers time! Nina, work your magic.']),
 'nina_takes': (N, ['Thanks, Rex. Now then, how many big ones would you like?', "Lovely. Big ones, little ones... what's it to be?", 'Thank you, Rex. So, how many from the top?', 'Hello again. How many big ones?', 'Right then. Big ones or little ones?']),
 'big_0': (N, ['Six little ones. Ooh, brave.']),
 'big_1': (N, ['One large, and five small.']),
 'big_2': (N, ['Two large, and four small. A classic.']),
 'big_3': (N, ['Three large, and three small.']),
 'big_4': (N, ['All four large ones? Feeling confident, are we?']),
 'target_intro': (N, ['And your target is...', 'Your target...', 'Here comes the target...']),
 'n_clock_30': (N, ['Thirty seconds. Take your time.', 'Your thirty seconds start now.']),
 'n_clock_45': (N, ['Forty-five seconds. Take your time.', 'Your forty-five seconds start now.']),
 'n_clock_60': (N, ['A full minute. Take your time.', 'Your sixty seconds start now.']),
 'n_clock_0': (N, ['No clock. Take all the time you need.', 'No rush. Lock in whenever you are ready.']),
 'n_clock_90': (N, ['Ninety seconds. Plenty of time.', 'A minute and a half. Enjoy it.']),
 'n_grace': (N, ["That's time. Seven seconds to lock it in.", "That's the clock. Lock in your answer."]),
 'n_exact': (N, ["Spot on. That's ten points.", 'Perfect. Right on the target.', 'Exactly right. Very nice working.', 'Bang on! Ten points.', 'Lovely. Right on the nose.']),
 'n_close5': (N, ['Ooh, so close. Seven points.', "Just a whisker away. That's seven points.", 'So nearly there. Seven points for that.']),
 'n_close10': (N, ['Not bad at all. Within ten, so five points.', 'Within ten. Five points, well done.']),
 'n_far': (N, ["A little too far this time, I'm afraid.", 'No points this time. Never mind.', 'Not close enough this time, sadly.']),
 'n_none': (N, ["No answer? Don't worry. Sums aren't for everyone."]),
 'n_solve_yes': (N, ['And it could be done. Have a look at the working.', "It was possible. I've put the solution up for you.", "It could be done. Here's how I'd do it.", 'There was a way. Let me show you.']),
 'n_solve_no': (N, ["And actually, that one couldn't be reached exactly. A tricky one."]),
 'nina_back': (N, ['Back to you, Rex.', "That's the numbers. Rex?", 'Over to you, Rex.']),
 'rex_thanks': (R, ['Thanks, Nina.', 'Cheers, Nina. Marvellous as ever.', 'Thank you, Nina. Brilliant.']),
 'conundrum': (R, ["And now, fingers on buzzers. It's time for the conundrum.", "It all comes down to this. It's the conundrum.", 'Here it is. The conundrum. Fingers on buzzers!']),
 'c_right': (R, ["Yes! That's correct. Ten points.", "That's it. Well done, you!", 'Correct! Brilliant buzzing!']),
 'c_wrong': (R, ["Ooh, no. I'm afraid that's wrong.", "No, that's not it, sorry.", "Oh, no, that's not the one."]),
 'c_cpu': (R, ["Your opponent's buzzed in... and got it.", 'Ah, beaten to the buzzer.', "Oh, they've got there first."]),
 'c_nobody': (R, ["And time's up. Nobody got it.", "Time's up, and that one stumped everybody."]),
 'f_win': (R, ["And that's the end of the game... and you've won! Congratulations.", "You're tonight's champion. Brilliant stuff.", "You've won! What a performance. Well done!"]),
 'f_lose': (R, ["That's the end of the game, and I'm afraid your opponent has done it tonight. Better luck next time.", "Not your night, I'm afraid. Your opponent takes the game.", "They've just edged it tonight. Hard luck."]),
 'f_draw': (R, ["It's a draw! We just can't separate you.", 'A dead heat! Honours even.']),
 'f_friend': (R, ["And that's the game. Well played, both of you."]),
 'goodbye': (R, ['So, from me, Rex, and from Nina... goodbye!', "That's all for now. Goodbye.", "That's all from us. Goodbye!"]),
 'nina_bye': (N, ['Goodnight.', 'See you next time.', 'Bye, everyone.']),
 'daily_welcome': (R, ["Welcome to today's daily challenge. Same letters, same numbers, same conundrum for everyone in the country. Let's see what you can do.", "It's the daily challenge! Everyone gets exactly the same puzzles today. Good luck."]),
 'daily_end': (R, ["And that's today's daily challenge done. Let's see how you rank.", "That's your score for today. Come back tomorrow for a brand new challenge."]),
 'f_streak': (R, ['And that keeps your winning streak going!', 'Another win for the streak. Keep it up!']),
 'f_champ': (R, ["Eight wins in a row! You're a full champion! Absolutely magnificent!", "That's eight straight wins. A true champion! Take a bow!"]),
 'rematch': (R, ['A rematch! Oh, I love a rematch.', 'They want a rematch! Here we go again.']),
 'online_hello': (R, ["Welcome to an online game of Tiles and Targets. Two players, one clock. Let's play!"]),
 'l_offboard': (R, ["Ah, that needs letters that aren't on the board, I'm afraid.", "Oh, careful! That uses a letter we haven't got."]),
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
# the player's own name (settings: "What should Rex call you?")
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import names
for n in names.ALL:
    for g, t in names.LINES.items():
        script[f'{g}_{names.slug(n)}'] = {'who': R, 'text': t.format(n)}
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, 'script.json'), 'w') as f:
    json.dump(script, f, indent=0, ensure_ascii=False)
print(len(script), 'lines')
