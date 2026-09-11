"""
recruit_lines.py — скриптованные линии диалога.
Редактируй прямо здесь. Каждая линия — список вариантов.
"""

import random

LINES = {
    1: [
        "Cool if I buy a few brews off ya?",
        "Alright if I could buy a couple brews from you?",
        "Would it be cool if I bought a few brews off ya?",
        "Cool if you could sell me a few brews?",
        "Would you mind selling me a couple brews?",
        "Cool if I snagged a couple brews from ya?",
        "Would ya mind if i snagged a couple brews off ya?",
        "Think I could buy a few brews off ya?",
    ],
    2: [
        "I'm such a chungus I forgot to restock haha",
        "I'm too much of a chungus and forgot to restock haha",
        "I'm a clown and forgot to restock haha",
        "My brain was afk and forgot to restock lmao",
        "I'm an idiot and forgot to restock ofc lmao",
        "Forgot to restock ofc.. ffs",
        "I'm such a muppet I forgot to restock haha",
        "I somehow forgot to restock lmao",
    ],
    3: [
        "Thanks my guy :D", "Cheers legend", "Much love legend",
        "Thank you my guy", "Aye cheers man <3", "Cheers bro helps a ton",
        "Appreciate you boss", "tyvm legend", "Big thanks boss",
    ],
    4: [
        "Hows the luck been recently?", "Hows the rng been recently?",
        "Any spoonage recently?", "You been spooned at all recently?",
        "Any decent drops recently?", "Any luck come ur way lately?",
        "You manage to pull anything recently?", "You get anything nice lately?",
        "How's your luck been lately?",
    ],
    5: [
        "I haven't been trying much, helping iron mates",
        "I've not really been trying, been helping iron mates",
        "I've not really focused on it, just helping iron mates",
        "I haven't really tried lately, helping irons mostly",
        "I'd probably have a few more purps if I wasn't helping these irons lmao",
        "I've just been helping iron mates more than anything",
        "Been busy helping irons, so nothing for me really",
        "Been too busy helping irons to actually try for purps lol",
        "Been helping irons nonstop lately so not had any decent drops",
    ],
    6: [
        "gonna help my iron mates now, but we can run it another time if ur down",
        "going to help my iron crew, but we can run it another time if ur down",
        "Going to help iron mates, but shoot me a message for a future raid if u want",
        "I've got iron duties rn, but if u wanna run some in the future hmu",
        "I'm busy helping irons atm, but message me if you wanna raid later",
        "I'm off to help irons now, but let's run it later if ur down",
        "Gonna help the irons for now, but we can raid another time if ur down",
        "Doing the iron help right now, but feel free to msg me later if u wanna run some",
    ],
    7: [
        "Added you, but I've got private chat turned off while I raid",
        "Added you, just have PMs turned off right now while i raid",
        "I've added you, but my private is off right now while raiding",
        "Added you, though my PMs are off right now while I raid",
        "Added you just private chat is off atm while raiding",
        "I added you, just pms are off atm while raiding",
        "I've got you added but priv off while I raid",
        "Got you added man, just priv off while I do these raids",
    ],
    8: [
        "Gl man hopping over to the irons ill catch ya",
        "Gonna hop to my iron boys ill catch ya later man gl",
        "Goodluck, heading to irons now take care man",
        "Good luck man, heading to help irons take care",
        "Gl my dude, jumping over to irons ill catch ya <3",
        "Hopping across to the iron boys ill catch ya later man gl",
        "Off to the iron mates ill catch ya later dude gl",
        "Hopping to the iron crew ill catch ya later man gl <3",
        "I'm off to these irons but goodluck man ill catch ya soon <3",
    ],
    "decline": [
        "np lol gl!", "fair enough, cya!", "no worries gl!",
        "all good man gl!", "no stress, take care!",
    ],
}

def pick(line_num):
    options = LINES.get(line_num, [])
    if not options:
        return f"[Line {line_num} пустая]"
    return random.choice(options)

def pick_decline():
    return random.choice(LINES["decline"])