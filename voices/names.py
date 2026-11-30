"""Names Rex can say. Each one gets three short recorded lines (welcome, praise, win).
Add a name here and the next build records it."""
GIVEN = """
Aaron Abbie Abdul Abigail Adam Adrian Aidan Aisha Alan Alex Alexander Alexandra Alfie Alice Alison Amanda Amber Amelia Amir Amy Andrea Andrew Andy Angela Anita Ann Anna Anne Annie Anthony Archie Arthur Ash Ashley Austin Ava
Barbara Barry Ben Benjamin Beth Bethany Bill Billy Bob Bobby Brandon Brenda Brian Bruce Callum Cameron Carl Carol Caroline Carolyn Catherine Charlie Charles Charlotte Chloe Chris Christine Christopher Claire Clare Colin Connor Craig
Daisy Dan Daniel Danielle Danny Darren Dave David Dawn Dean Deborah Debbie Declan Dennis Derek Diane Dominic Donna Dylan Eddie Edward Eileen Eleanor Elaine Elizabeth Ella Ellie Elliot Emily Emma Eric Erin Ethan Eve Evie
Faisal Fatima Fiona Florence Frank Freddie Freya Gail Gareth Gary Gavin Gemma Geoff George Georgia Gill Glen Gordon Grace Graham Hannah Harley Harriet Harrison Harry Harvey Hassan Hayley Heather Helen Henry Holly Hugh
Ian Imran Isaac Isabel Isabella Isla Ivy Jack Jackie Jacob Jade Jake James Jamie Jan Jane Janet Jasmine Jason Jay Jayden Jean Jeff Jen Jennifer Jenny Jess Jessica Jill Jim Jo Joan Joanne Joe Joel John Jon Jonathan Jordan
Joseph Josh Joshua Joy Joyce Julia Julie June Karen Kate Katie Kathleen Kay Keith Kelly Ken Kerry Kevin Kieran Kim Kirsty Kyle Laura Lauren Layla Leah Lee Leo Leon Lewis Liam Lily Linda Lisa Logan Lola Louis Louise Lucas Lucy
Luke Lynn Mags Mandy Margaret Maria Marie Mark Martin Mary Mason Matt Matthew Maureen Max Maya Megan Mel Melanie Mia Michael Michelle Mike Millie Mohammed Molly Muhammad Nadia Natalie Nathan Neil Niamh Nicola Nicole Nigel Niki Noah
Olivia Ollie Oliver Omar Oscar Owen Paige Pam Patricia Patrick Paul Paula Pauline Pete Peter Phil Philip Phoebe Poppy Priya Rachel Raj Ravi Rebecca Reece Rhys Richard Rob Robert Robyn Rose Rosie Ross Rory Ruby Ruth Ryan
Sadie Sally Sam Samantha Samuel Sandra Sara Sarah Scarlett Scott Sean Seb Shane Sharon Shaun Sheila Simon Sophia Sophie Stacey Stephanie Stephen Steve Stuart Sue Susan Tariq Teresa Terry Theo Thomas Tim Toby Tom Tommy Tony
Tracey Tyler Valerie Vicky Victoria Vincent Wayne Wendy Will William Yasmin Yusuf Zach Zara Zoe
""".split()
NICKNAMES = """
Gaz Baz Daz Kaz Shaz Jonno Robbo Smithy Jonesy Bex Becky Mo Tash Liv Charlie Frankie Stevie Gaby Lexi Izzy Ellie Lottie Tilly Hattie Jazz Ted Teddy Alfie Bertie Dougie Fred Jock Kenny Nobby Pip Ricky Sid Wills
""".split()
TITLES = ['Champ', 'Boss', 'Captain', 'Chief', 'Professor', 'Maestro', 'Your Majesty', 'Superstar', 'Genius', 'Legend', 'Sunshine', 'Ace']
ALL = list(dict.fromkeys(GIVEN + NICKNAMES + TITLES))     # keeps order, drops repeats
def slug(n): return ''.join(c for c in n.lower() if c.isalpha())
LINES = {'me_hi': 'Welcome along, {}!', 'me_wow': 'Brilliant, {}!', 'me_win': "You've won, {}! Well done!"}
