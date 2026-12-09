# Human Severity Annotation Guide (`annotation/`)

Please label every row in your assigned CSV (`annotator_A.csv` or `annotator_B.csv`) independently, without consulting other annotators or reference labels.
Enter **exact spelling** in the `label` column: `None`, `Low`, `Medium`, or `High`. Use `notes` for sarcasm, ambiguous code-mixing, or uncertainty.

## Severity Class Definitions

| Label | Definition | Moderation Criterion |
|---|---|---|
| **None** | Neutral, conversational, positive, or educational/quoting discussion of safety without targeting or attacking anyone. | No action required |
| **Low** | Mild profanity, teasing, playful banter, or untargeted rudeness lacking repeated personal coercion or physical threats. | Monitor |
| **Medium** | Targeted personal insults, persistent/identity-based harassment, slurs directed at an individual or group, or manipulative coercion without explicit violence. | Short-term review |
| **High** | Explicit threats of violence or self-harm, extreme hate speech/severe slurs, blackmail, doxxing, or credential/financial extortion attempts. | Immediate review |

## Training Examples (3 per class, handles/URLs stripped)

### `None`
1. `He is going to win!`
2. `அண்ணன் அக்கா சூப்பர்`
3. `it's across 75k likes in 20 mins.... thala nee va...`

### `Low`
1. `bitch u bs how fck yah &#9996;&#65039;&#128553;&#128514;&#128514;&#128080;&#128079;&#128526;&#128129;`
2. `s1 s2 :ok seri. yedho. sequels dhan trend illa s3: Daivamai! kaphathunga, endha punch dialogues innaku mudiyala. s4:DAI.avala dhan, kathi enga da?`
3. `Also love angry old Irish bartenders "pussies have one beer and ask for a glass of water, fuck them I ignore that shit"`

### `Medium`
1. `Still blaming Bush? Fucking retard`
2. `Its time for the refugees to go home. Inclusion failed #sendthemback`
3. `பையத்தியகார கிளட்டு நாயே`

### `High`
1. `Intha padam nalla odanumna bigil kuda motha vendam`
2. `ஏண்டி கிழட்டு ப***** அந்த புண்டைய கிழிச்சு புளிகுலம் போஜ்புரி கானா புண்டா மவளே தேவிடியா ப***** போல`
3. `Dei potato director, Jayalalitha poda sonna ava friend Sasi kala va face ah pootu vechu iruka *tha saavu adi unaku iruku daww gommala`
