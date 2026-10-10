> This is a page from the ElevenLabs documentation. For a complete page index, fetch https://elevenlabs.io/docs/llms.txt. For the full documentation in a single file, fetch https://elevenlabs.io/docs/llms-full.txt.

# Professional Voice Cloning

![Professional voice cloning feature](/docs/_fern-files/elevenlabs.docs.buildwithfern.com/1d01dc823cfce0a18de62027f92f80471d8e95604956a951bb858c2b45a8a2d0/assets/images/product-guides/voices/voice-cloning/voice-cloning-pvc-feature.webp)

## Creating a Professional Voice Clone

When cloning a voice, it's important to consider what the AI has been trained on: which languages and what type of dataset. Read more about each individual model and their strengths on the [Models page](/docs/overview/models).

## Guide

> **Warning**
>
> If you are unsure about what is permissible from a legal standpoint, please consult the [Terms of Service](https://elevenlabs.io/terms-of-use) and our [AI Safety information](https://elevenlabs.io/safety) for more information.

### Navigate to the Professional Voice Cloning page

In the ElevenLabs dashboard, select the **Voices** section on the left, then click **Create Voice**.

From the pop-up, select **Professional Voice Clone**.

### Upload your audio

> **Warning**
>
> Professional Voice Clones do not currently support singing. Audio recordings must consist of
> spoken voice only.

![Create a new Professional Voice Clone](/docs/_fern-img/84134ac62c71531ac93d090030d9651bf428dc90802c17b33ad924973b6560c2.webp)

Upload your audio samples by clicking **Upload samples**.

If you don't already have pre-recorded training audio, you can also record directly into the interface by selecting **Record yourself**. We've included sample scripts for narrative, conversational and advertising purposes. You can also upload your own script.

### Check the feedback on sample length

Once your audio has been uploaded, you will see feedback on the length of your samples. For the best results, we recommend uploading at least an hour of training audio, and ideally as close to three hours as possible.

![Create a new Professional Voice Clone](/docs/_fern-img/868803a15dac167dc8b97930436273e7196314e7a66a5db95ef2c16e7806c753.webp)

### Process your audio

Once your audio samples have been uploaded, you can process them to improve the quality. You can remove any background noise, and you can also separate out different speakers, if your audio includes more than one speaker. To access these options, click the **Audio settings** button next to the clip you want to process.

![Create a new Professional Voice Clone](/docs/_fern-img/2ad9fdf1aff0635cdf884d77da4dc6be7d77e7596601ebde4cb0bf50ecc80e37.webp)

### Verify your voice

Once everything is recorded and uploaded, you will be asked to verify your voice. To ensure a smooth experience, please try to verify your voice using the same or similar equipment used to record the samples and in a tone and delivery that is similar to those present in the samples. If you do not have access to the same equipment, try verifying the best you can. If it fails, you can either wait 24 hours to try verification again, or reach out to support for help.

### Wait for your voice to complete fine tuning

Before you can use your voice, it needs to complete the fine tuning process. You can check the status of your voice in My Voices while it's processing. You'll be notified when it's ready to use.

### Use your voice clone

Under the **Voices** section in the dashboard, select the **Personal** tab, then click **Use** next to your voice clone to begin using it.

There are a few things to be mindful of before you start uploading your samples, and some steps that you need to take to ensure the best possible results.

### Record high quality audio

Professional Voice Cloning is highly accurate in cloning the samples used for its training. It will create a near-perfect clone of what it hears, including all the intricacies and characteristics of that voice, but also including any artifacts and unwanted audio present in the samples. This means that if you upload low-quality samples with background noise, room reverb/echo, or any other type of unwanted sounds like music or multiple people speaking, the AI will try to replicate all of these elements in the clone as well.

### Ensure there's only a single speaking voice

Make sure there's only a single speaking voice throughout the audio, as more than one speaker or excessive noise or anything of the above can confuse the AI. This confusion can result in the AI being unable to discern which voice to clone or misinterpreting what the voice actually sounds like because it is being masked by other sounds, leading to a less-than-optimal clone.

### Provide enough material

Make sure you have enough material to clone the voice properly. The bare minimum we recommend is 30 minutes of audio, but for the optimal result and the most accurate clone, we recommend closer to 2-3 hours of audio. The more audio provided the better the quality of the resulting clone.

### Keep the style consistent

The speaking style in the samples you provide will be replicated in the output, so depending on what delivery you are looking for, the training data should correspond to that style (e.g. if you are looking to voice an audiobook with a clone of your voice, the audio you submit for training should be a recording of you reading a book in the tone of voice you want to use). It is better to just include one style in the uploaded samples for consistencies sake.

### Use samples speaking the language you want the PVC to be used for

It is best to use samples speaking where you are speaking the language that the PVC will mainly be used for. Of course, the AI can speak any language that we currently support. However, it is worth noting that if the voice itself is not native to the language you want the AI to speak - meaning you cloned a voice speaking a different language - it might have an accent from the original language and might mispronounce words and inflections. For instance, if you clone a voice speaking English and then want it to speak Spanish, it will very likely have an English accent when speaking Spanish. We only support cloning samples recorded in one of our supported languages, and the application will reject your sample if it is recorded in an unsupported language.

See the examples below for what to expect from a good and bad recording.

For now, we only allow you to clone your own voice. You will be asked to go through a verification process before submitting your fine-tuning request.

## Tips and suggestions

#### Professional Recording Equipment

#### Professional Recording Equipment

Use high-quality recording equipment for optimal results as the AI will clone everything about the audio. High-quality input = high-quality output. Any microphone will work, but an XLR mic going into a dedicated audio interface would be our recommendation. A few general recommendations on low-end would be something like an Audio Technica AT2020 or a Rode NT1 going into a Focusrite interface or similar.

#### Use a Pop-Filter

#### Use a Pop-Filter

Use a Pop-Filter when recording. This will minimize plosives when recording.

#### Microphone Distance

#### Microphone Distance

Position yourself at the right distance from the microphone - approximately two fists away from the mic is recommended, but it also depends on what type of recording you want.

#### Noise-Free Recording

#### Noise-Free Recording

Ensure that the audio input doesn't have any interference, like background music or noise. The AI cloning works best with clean, uncluttered audio.

#### Room Acoustics

#### Room Acoustics

Preferably, record in an acoustically-treated room. This reduces unwanted echoes and background noises, leading to clearer audio input for the AI. You can make something temporary using a thick duvet or quilt to dampen the recording space.

#### Audio Pre-processing

#### Audio Pre-processing

Consider editing your audio beforehand if you're aiming for a specific sound you want the AI to output. For instance, if you want a polished podcast-like output, pre-process your audio to match that quality, or if you have long pauses or many "uhm"s and "ahm"s between words as the AI will mimic those as well.

#### Volume Control

#### Volume Control

Maintain a consistent volume that's loud enough to be clear but not so loud that it causes distortion. The goal is to achieve a balanced and steady audio level. The ideal would be between -23dB and -18dB RMS with a true peak of -3dB.

#### Sufficient Audio Length

#### Sufficient Audio Length

Provide at least 30 minutes of high-quality audio that follows the above guidelines for best results - preferably closer to 2+ hours of audio. The more quality data you can feed into the AI, the better the voice clone will be. The number of samples is irrelevant; the total runtime is what matters. However, if you plan to upload multiple hours of audio, it is better to split it into multiple \~30-minute samples. This makes it easier to upload.

## FAQ

<tbody>
  <tr>
    <td>
      #### What is the difference between Instant Voice Cloning and Professional Voice Cloning?

      [Professional Voice Cloning](/docs/eleven-creative/voices/voice-cloning/professional-voice-cloning), unlike [Instant Voice Cloning](/docs/eleven-creative/voices/voice-cloning/instant-voice-cloning) which lets you quickly clone voices with less than 2 minutes of audio, allows you to train a more realistic model of your voice. This is achieved by training a dedicated model on a large set of voice data to produce a model that’s virtually indistinguishable from your original voice.

      Since Professional Voice Clones require fine-tuning and training, it will take some time before you can use your voice clone. Giving an estimate is challenging as it depends on the number of people in the queue before you and a few other factors, but usually fine-tuning will take 3-6 hours.

      You will receive an email notification once your Professional Voice Clone is ready.
    </td>
  </tr>

  <tr>
    <td>
      #### Can I create a Professional Voice Clone of someone else's voice?

      No. You can only create a Professional Voice Clone of your own voice. Even with their consent, you cannot clone someone else’s voice. All Professional Voice Clones require a verification process to confirm that the voice belongs to you.

      If someone wants to share their voice with you, they can create and verify a Professional Voice Clone on their own account, then share it with you privately using a sharing link. Learn more in our article: [How do I share a voice?](/docs/help-center/product/voices/my-voices/how-do-i-share-a-voice)
    </td>
  </tr>

  <tr>
    <td>
      #### How many Professional Voice Clones (PVCs) can I have?

      Professional Voice Clone (PVC) slots vary by subscription tier:

      \


      **Base PVC Slots**

      * Free and Starter plan: No PVC slots available
      * Creator, Pro, and legacy Scale plan: 1 PVC slot
      * Scale and legacy Business plan: 3 PVC slots
      * Business plan: 10 PVC slots
      * Enterprise plan: Custom number of PVC slots

      \


      **Additional PVC Slots**

      You can earn additional PVC slots when a Professional Voice Clone you have shared with the [Voice Library](https://elevenlabs.io/app/voice-library) is marked as Studio Quality.

      * Studio Quality review only applies to voices you have shared with the Voice Library
      * After your voice is accepted into the Voice Library, Studio Quality review happens automatically. It is not immediate
      * If your shared PVC is marked as Studio Quality, you automatically receive an additional PVC slot
      * This can happen multiple times if multiple shared voices are marked as Studio Quality
      * You cannot create more PVCs unless you either:
        * Earn extra slots through Studio Quality review of voices shared with the Voice Library
        * Upgrade to Scale or above

      **Important Notes**

      * Professional Voice Clones can only be used to clone your own voice
      * If you downgrade below the Creator tier, your PVC will remain on your account, but you won't be able to use it until you upgrade to Creator or above
      * The total number of custom voices you can have (including PVCs) depends on your subscription tier
    </td>
  </tr>

  <tr>
    <td>
      #### How do I add or upgrade the models used to train my Professional Voice Clone?

      All Professional Voice Clones (PVCs) will automatically train on the Flash v2.5, Turbo v2.5 and Multilingual v2 models. PVCs trained on English audio will also automatically train on the Flash v2 and Turbo v2 models.

      If you have an existing PVC, you now have the option to fine-tune on additional models. In the future, if new models are released that support fine-tuning, you will receive a notification. This is shown by an exclamation icon, which will appear to the right of your voice in the voice list in [My Voices.](https://elevenlabs.io/app/voice-lab) Hovering over this icon will display the notification.



      ![](/docs/_fern-img/87eadcea0297fa3c147d36c190c117a4f1feb2a25aa201082615a9e71f1ad14f.webp)



      To start the fine-tuning process, hover over the name of your voice in the list in [My Voices,](https://elevenlabs.io/app/voice-lab) and you will see all available models. Models that the voice has already been fine-tuned on will be displayed with a tick icon, and models that are available for fine-tuning will be displayed with a plus icon. To begin fine tuning, just click on the model.

      ![](/docs/_fern-img/244445ebcacf0185f0cf89fbb06ad9ca34d2376e34c8900cb49de163f2b2226f.webp)

      While the voice is fine-tuning, you can hover over the model name to see the progress. Please note that due to voice caching, you may need to refresh the page to see the latest progress. Once the fine-training has been completed, you will be notified both in-app and by email.
    </td>
  </tr>

  <tr>
    <td>
      #### What does the status of my Professional Voice Clone mean?

      Your Professional Voice Clone will go through a few different stages while it is processing. These stages are reflected in the status shown for your Professional Voice Clone in [My Voices](https://elevenlabs.io/app/voice-lab).

      To view the current status, find your voice in the list and look at the icons displayed to the right.



      **Draft:** This status means that your voice is incomplete. Generally this is either
      because you haven't completed creating the voice, or you haven't verified the voice yet.

      ![](/docs/_fern-img/6d3f8b497dcb56c5ac48f87906f196f49fce5518dbe1f3e700df2f91ebbc1378.webp)

      To go through the verification process, click the tick icon.

      ![](/docs/_fern-img/5e4e259056fdcee35a751b0d7ca2a463019a47469f95cabc9ed359f7f51fc5fe.webp)

      To go back to the voice creation process, click **More actions** (three dots) and select **Edit voice**.



      Once you've verified your voice, it will need to fine-tune on our models before you can use it. You can track this process by hovering over the name of your voice in [My Voices](https://elevenlabs.io/app/voice-lab). You'll see all available models listed here, with an icon to indicate the status for each model.

      ![](/docs/_fern-img/d4820b45f5fb4a89f76d3b5ef5ed2992bbf515eacac039c67596c055f136b67c.webp)



      Hover over the name of the model for more information, and you will see one of the following:

      **The training run has been scheduled**: This means that your voice is waiting for a
      slot to open up so it can be trained. The length of time that your voice will be queued will depend
      on how many other voices are also in the queue.

      **Creating dataset** and **Running fine-tuning**: Once a slot opens up, it
      will begin the fine-tuning process. This can take between 6-24 hours. You'll see how far through
      each step in the training process your voice is, indicated by a percentage.

      **We are sorry the training run experienced issues and has been retried. No further action is
      required**

      This means that something went wrong, but your voice has been automatically queued to retry the
      fine-tuning process. Your voice should successfully complete the fine-tuning process on the next
      try, but if you experience multiple failures, please contact support by emailing us at
      [support@elevenlabs.io](mailto:support@elevenlabs.io).

      **Voice is ready to be used with the model**: This means that the fine-tuning process
      for this model has been completed, and you can now use your voice with this model.

      **Click to start fine-tuning**: Some models do not train automatically, and you will
      need to click the model name to begin fine-training. If additional models have become available for
      your voice to fine-tune on, you'll see an exclamation icon next to your voice.

      ![](/docs/_fern-img/7fe7278b67a7f9697c1a6190837fb110fd53e64ddb3513b4cc351292a077740e.webp)

      To begin the fine-tuning process, just hover over your voice's name and click the name of the model.
    </td>
  </tr>

  <tr>
    <td>
      #### When will my Professional Voice Clone (PVC) be ready?

      Professional Voice Cloning involves training (fine-tuning) the model on large sets of a particular speaker’s voice to create a custom model.

      Once you've uploaded your samples and verified your voice, your Professional Voice Clone will be added to the queue. The estimated training time is roughly 3-6 hours. This is dependent on a few factors, so it is hard to give an exact estimate. Unfortunately, it can sometimes take longer.

      You can check the current status of your voice in [My Voices.](https://elevenlabs.io/app/voice-lab) For more information, please see [What does the status of my Professional Voice Clone mean?](/docs/help-center/product/voices/voice-cloning/what-does-the-status-of-my-professional-voice-clone-mean)

      When your PVC has completed the fine-tuning process, you will receive notifications in-app and by email letting you know that your voice is now ready for use.
    </td>
  </tr>

  <tr>
    <td>
      #### My professional voice clone failed or is delayed, what can I do?

      After you've verified your voice, it will need to fine-tune on our models before you will be able to use it. While this is happening, you can check the status of your voice in [My Voices](https://elevenlabs.io/app/voice-lab) by hovering over the name of your voice. This will show you all the available models for your voice. To check the status for each model, hover over the model's name.

      If something went wrong, then you may see the following status:

      **We are sorry the training run experienced issues and has been retried. No further action is required.** This means that something went wrong. but your voice has been automatically queued to
      retry the fine-tuning process. Your voice should successfully complete the fine-tuning process on
      the next try, but if you experience multiple failures, this might be an issue with the dataset that
      the AI cannot resolve.

      You can try to resolve this by deleting the voice and uploading the data again, starting from the beginning. This has been shown to help some users.

      If this doesn't resolve the issue, you may need to review your training audio and potentially use different training audio.

      You can always contact support by emailing us at [support@elevenlabs.io](mailto:support@elevenlabs.io) if you're experiencing failures during the fine-tuning process.
    </td>
  </tr>

  <tr>
    <td>
      #### What can I do if I failed to verify my Professional Voice Clone (PVC)?

      If you fail all your verification attempts during the creation of your professional voice clone, you can wait 24 hours, after which time you will be able to retry the process.

      You can also contact support by emailing [support@elevenlabs.io](mailto:support@elevenlabs.io) so they can look into it for you. If everything looks correct, they will reset your verification attempts so you can retry the process.

      Here are some recommendations to help you successfully verify your Professional Voice Clone:

      * Make sure that your web browser is allowed to use your microphone and that you are not muted.
      * Ensure that the recorded audio from your computer microphone sounds similar to the audio uploaded for cloning, without any background noise or other external audio interference.
      * Try to speak in a similar style to the audio you used to train the voice.
      * Read each verification line only once, then press **Stop** to stop recording. Reading the line more than once can cause the verification process to fail.
    </td>
  </tr>

  <tr>
    <td>
      #### How can I delete my unverified Professional Voice Clone (PVC)?

      Unfortunately, this is not possible. As mentioned during the setup process of your Professional Voice Clone (PVC), once you advance to the verification stage, you are locked in until you've verified your voice.

      If you need help with your Professional Voice Clone, please contact support by emailing us at [support@elevenlabs.io](mailto:support@elevenlabs.io).
    </td>
  </tr>

  <tr>
    <td>
      #### What languages are supported with Professional Voice Cloning?

      Professional Voice Cloning supports all languages available in the Eleven v4 model family — 90+ languages in total.

      The Eleven v4 model family supports 90+ languages, including:

      *Afrikaans (afr), Amharic (amh), Arabic (ara), Armenian (hye), Assamese (asm), Asturian (ast), Azerbaijani (aze), Belarusian (bel), Bengali (ben), Bosnian (bos), Bulgarian (bul), Burmese (mya), Cantonese (yue), Catalan (cat), Cebuano (ceb), Croatian (hrv), Czech (ces), Danish (dan), Dutch (nld), English (eng), Estonian (est), Filipino (fil), Finnish (fin), French (fra), Fula/Pulaar (ful), Galician (glg), Georgian (kat), German (deu), Greek (ell), Gujarati (guj), Hausa (hau), Hebrew (heb), Hindi (hin), Hungarian (hun), Icelandic (isl), Indonesian (ind), Italian (ita), Japanese (jpn), Javanese (jav), Kamba (kam), Kannada (kan), Kazakh (kaz), Korean (kor), Kyrgyz (kir), Lao (lao), Latvian (lav), Lingala (lin), Lithuanian (lit), Luganda (lug), Luxembourgish (ltz), Macedonian (mkd), Malay (msa), Malayalam (mal), Maltese (mlt), Mandarin Chinese (cmn), Māori (mri), Marathi (mar), Mongolian (mon), Nepali (nep), Norwegian Bokmål (nob), Occitan (oci), Odia (ori), Pashto (pus), Persian (fas), Polish (pol), Portuguese, Brazil (por), Punjabi (pan), Romanian (ron), Russian (rus), Serbian (srp), Shona (sna), Sindhi (snd), Slovak (slk), Slovenian (slv), Somali (som), Sorani Kurdish (ckb), Spanish, LatAm (spa), Swahili (swa), Swedish (swe), Tajik (tgk), Tamil (tam), Telugu (tel), Thai (tha), Turkish (tur), Ukrainian (ukr), Urdu (urd), Uzbek (uzb), Vietnamese (vie), Welsh (cym), Wolof (wol), Zulu (zul).*
    </td>
  </tr>

  <tr>
    <td>
      #### What files do you accept for voice cloning?

      For Instant Voice Cloning and Professional Voice Cloning, we accept a range of file types. We strongly recommend MP3 at 192kbps or above.

      **Recommended format**

      * MP3, 192kbps or higher

      **Recommended length**

      * Instant Voice Cloning: 1–2 minutes of good audio
      * Professional Voice Cloning: 30–180 minutes of good audio

      Uncompressed formats such as WAV usually do not improve clone quality, and they can cause problems with the upload process. Focus on recording quality instead: use a clean recording with no background noise, room reverb, or multiple speakers, at a consistent volume and tone, without long gaps of silence.

      For more information, see [Instant Voice Cloning (IVC)](/docs/eleven-creative/voices/voice-cloning/instant-voice-cloning) and [Professional Voice Cloning (PVC)](/docs/eleven-creative/voices/voice-cloning/professional-voice-cloning).
    </td>
  </tr>

  <tr>
    <td>
      #### Are there any restrictions on what voices I can upload for voice cloning?

      At ElevenLabs, we’re fully committed both to respecting intellectual property rights and to implementing safeguards against the potential misuse of our technology:

      * We only partner with clients who adhere to our [Terms of Service](https://elevenlabs.io/terms-of-use) and [Prohibited Use Policy](https://elevenlabs.io/use-policy), which prohibit malicious use of our technology towards any purpose which can be deemed illegal or harmful;
      * We seek to support voice owners and their licensors in claiming their rights and all known infringements will be reviewed and actioned;
      * All audio generated by our models can be instantly traced back to the user responsible for the generation.

      The technology we’re developing is new and clear regulation is yet to be introduced. Part of our goal as an AI research lab is to spread awareness about the existence of this technology, its potential, as well as its limitations.
    </td>
  </tr>

  <tr>
    <td>
      #### Are there any tips to get good-quality cloned voices?

      For a full guide, we highly recommend you read our documentation about [Instant Voice Cloning](/docs/eleven-creative/voices/voice-cloning/instant-voice-cloning) and [Professional Voice Cloning](/docs/eleven-creative/voices/voice-cloning/professional-voice-cloning).

      The bottom line is: good consistent input = good consistent output.

      Length

      * Instant Voice Cloning: 1 - 2 minutes of good audio
      * Professional Voice Cloning: 30 - 180 minutes of good audio

      Use the best and clearest audio clips that you can find. There should only be one speaker without background noise of interference and their voice should be loud and clear.

      Instead of using many clips of different quality just to increase the length, prioritize clips where the microphone quality is obviously very high and where the quality and tone is consistent throughout, rather than focusing on increasing the total runtime.

      Ensure that most of the dialogue in your clips aligns with the speaker's speaking style and intonation that you prefer the most. You don't want too many chunks of dialogue where the speaker deviates from the desired speech patterns you want to hear.

      If necessary, use a noise remover to reduce any background noise.

      You can find more information in our documentation [here](/docs/product-guides/voices/voice-cloning).
    </td>
  </tr>

  <tr>
    <td>
      #### Can I clone my voice in a language other than English?

      Yes. You can clone your voice in any language supported by Flash v2.5 and Multilingual v2. See the full list of supported languages [here](/docs/help-center/other/what-languages-do-you-support).

      You can also clone a voice speaking a language the AI does not support. The clone may capture the speaker’s tone, but it will not be able to speak that language, and results can be unpredictable. We do not recommend this.
    </td>
  </tr>

  <tr>
    <td>
      #### Can I export my voice clones?

      You cannot download or export your voice clones as standalone files. Voice clones stay in your ElevenLabs account.

      You can still use your ElevenLabs voices outside the ElevenLabs website. With your [API key](https://elevenlabs.io/app/settings/api-keys), third-party services can call the ElevenLabs API and generate speech with the voices in your account.

      If you want to recreate a clone later, keep the original audio samples you used to create it. Each clone will sound slightly different, even when you use the same audio.
    </td>
  </tr>

  <tr>
    <td>
      #### Why does my voice or accent not sound correct after cloning?

      ElevenLabs offers two cloning options:

      * **Instant Voice Cloning:** Fast results from about 1–3 minutes of audio. Works well for most voices, but may struggle with uncommon accents or unique voices.
      * **Professional Voice Cloning:** Higher fidelity, using 30 minutes to about 3 hours of audio. Fine-tuning usually takes 3–6 hours, and can take longer if many voices are queued.

      If Instant Voice Cloning does not capture your voice or accent well, try Professional Voice Cloning.

      You cannot change the accent or tone of a clone after it is created. To improve the result, change the audio samples you use. Small changes to the samples can make a large difference.
    </td>
  </tr>

  <tr>
    <td>
      #### What does the error 'No model found for this voice. Please select another voice' mean?

      You will see this error if you try to use your Professional Voice Clone (PVC) before it has completed the fine-tuning process and is available for use.

      When you create a PVC, it needs to go through a number of processes before it becomes available for use.  After you have verified your voice, it will be processed and queued for fine-tuning.   Depending on how many other voices are currently queued for fine-tuning, we estimate that this process will usually take between 3-6, but it can take up to 24 hours.

      You can check the progress of your PVC in My Voices by finding the voice in your list of voices, then clicking **View** to see more details.  You can hover over each model to see the current status.

      ![](/docs/_fern-img/ec34838a2fd40c5105c9196c356045b2963daf2490fd36c19f42bcb8f5359c86.webp)

      For more detail on what each status means, please see [What does the status of my Professional Voice Clone mean?](/docs/help-center/product/voices/voice-cloning/what-does-the-status-of-my-professional-voice-clone-mean)

      When your PVC has completed fine-tuning and is available for use, you will see a pop-up notification, and will also be notified by email.
    </td>
  </tr>
</tbody>