> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Gemini Native Format

> Call Gemini models using Google Native API format

* Call Gemini models using Google Native API format
* Supports synchronous and streaming generation methods
* Minimal parameters for quick start

## Usage Examples

### Generate Content

Endpoint:

```text theme={null} theme={null}
POST /v1beta/models/gemini-3-flash-preview:generateContent
```

Request body:

```json theme={null} theme={null}
{
  "contents": [
    {
      "role": "user",
      "parts": [
        {
          "text": "Summarize the goals of the new night mode in one sentence."
        }
      ]
    }
  ],
  "generationConfig": {
    "maxOutputTokens": 256,
    "temperature": 0.7
  }
}
```

### Stream Generate Content

Endpoint:

```text theme={null} theme={null}
POST /v1beta/models/gemini-3-flash-preview:streamGenerateContent
```

Request body:

```json theme={null} theme={null}
{
  "contents": [
    {
      "role": "user",
      "parts": [
        {
          "text": "Generate 5 short feature names for an AI writing assistant."
        }
      ]
    }
  ],
  "generationConfig": {
    "maxOutputTokens": 256
  }
}
```

### Multimodal Input

```json theme={null} theme={null}
{
  "contents": [
    {
      "role": "user",
      "parts": [
        {
          "text": "Describe the image and write concise alt text."
        },
        {
          "inlineData": {
            "mimeType": "image/png",
            "data": "BASE64_IMAGE_DATA"
          }
        }
      ]
    }
  ]
}
```

## Notes

* Use `generateContent` for complete JSON responses.
* Use `streamGenerateContent` for streaming generation.
* Put text instructions before multimodal parts when possible.


## OpenAPI

````yaml api-manual/chat-series/gemini-native-format.json POST /v1beta/models/{model}:{method}
openapi: 3.0.0
info:
  title: Gemini Native Format
  description: Native Gemini generateContent format for Google Gemini models.
  version: 1.0.0
servers:
  - url: https://api.poyo.ai
    description: Production server
security:
  - BearerAuth: []
paths:
  /v1beta/models/{model}:{method}:
    post:
      tags:
        - Text Series
      summary: Gemini Native Format
      description: Use the native Gemini request/response format.
      operationId: generateGeminiContent
      parameters:
        - name: model
          in: path
          required: true
          schema:
            type: string
            example: gemini-3-flash-preview
          description: 'Gemini model name. Example: `gemini-3-flash-preview`.'
        - name: method
          in: path
          required: true
          schema:
            type: string
            enum:
              - generateContent
              - streamGenerateContent
            example: generateContent
          description: >-
            Request method. Use `generateContent` for complete JSON responses
            and `streamGenerateContent` for streaming generation.
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/GeminiGenerateContentRequest'
            examples:
              basic:
                summary: Basic request
                value:
                  contents:
                    - role: user
                      parts:
                        - text: >-
                            Summarize the 'new night mode' requirements in 3
                            points and provide next steps.
      responses:
        '200':
          description: Content generated
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/GeminiGenerateContentResponse'
              examples:
                success:
                  summary: Successful response
                  value:
                    code: 200
                    data:
                      candidates:
                        - content:
                            role: model
                            parts:
                              - text: Hello! I'm pleased to introduce myself.
                          finishReason: STOP
                          index: 0
                      promptFeedback:
                        safetyRatings:
                          - category: HARM_CATEGORY_HATE_SPEECH
                            probability: NEGLIGIBLE
                          - category: HARM_CATEGORY_DANGEROUS_CONTENT
                            probability: NEGLIGIBLE
                          - category: HARM_CATEGORY_HARASSMENT
                            probability: NEGLIGIBLE
                          - category: HARM_CATEGORY_SEXUALLY_EXPLICIT
                            probability: NEGLIGIBLE
                    usageMetadata:
                      promptTokenCount: 15
                      candidatesTokenCount: 29
                      totalTokenCount: 44
                      thoughtsTokenCount: 0
                      promptTokensDetails:
                        - modality: TEXT
                          tokenCount: 15
components:
  schemas:
    GeminiGenerateContentRequest:
      type: object
      required:
        - contents
      properties:
        contents:
          type: array
          description: >-
            Conversation contents with roles and parts. Each content object may
            include a `role` (`user` or `model`) and a `parts` array containing
            text or inline data.
          items:
            $ref: '#/components/schemas/GeminiContent'
        generationConfig:
          $ref: '#/components/schemas/GeminiGenerationConfig'
          description: >-
            Generation configuration, including temperature, topP, topK,
            maxOutputTokens, and stopSequences.
        safetySettings:
          type: array
          description: Safety settings.
          items:
            $ref: '#/components/schemas/GeminiSafetySetting'
    GeminiGenerateContentResponse:
      type: object
      properties:
        code:
          type: integer
          example: 200
        data:
          $ref: '#/components/schemas/GeminiGenerateContentResult'
        usageMetadata:
          $ref: '#/components/schemas/GeminiUsageMetadata'
    GeminiContent:
      type: object
      required:
        - role
        - parts
      properties:
        role:
          type: string
          enum:
            - user
            - model
          description: Role type. Use `user` for user input and `model` for model output.
          example: user
        parts:
          type: array
          description: Parts list. Each part can contain text or inline data.
          items:
            $ref: '#/components/schemas/GeminiPart'
    GeminiGenerationConfig:
      type: object
      description: Generation configuration.
      properties:
        temperature:
          type: number
          minimum: 0
          maximum: 2
          description: Controls output randomness.
          example: 0.7
        topP:
          type: number
          minimum: 0
          maximum: 1
          description: Nucleus sampling parameter.
          example: 0.9
        topK:
          type: integer
          minimum: 1
          description: Top-k sampling parameter.
          example: 40
        maxOutputTokens:
          type: integer
          minimum: 1
          description: Maximum output tokens.
          example: 512
        stopSequences:
          type: array
          description: Stop sequences.
          items:
            type: string
    GeminiSafetySetting:
      type: object
      description: Safety setting.
      properties:
        category:
          type: string
          description: Safety category.
          example: HARM_CATEGORY_DANGEROUS_CONTENT
        threshold:
          type: string
          description: Blocking threshold.
          example: BLOCK_MEDIUM_AND_ABOVE
    GeminiGenerateContentResult:
      type: object
      properties:
        candidates:
          type: array
          items:
            $ref: '#/components/schemas/GeminiCandidate'
        promptFeedback:
          $ref: '#/components/schemas/GeminiPromptFeedback'
    GeminiUsageMetadata:
      type: object
      properties:
        promptTokenCount:
          type: integer
          example: 15
        candidatesTokenCount:
          type: integer
          example: 29
        totalTokenCount:
          type: integer
          example: 44
        thoughtsTokenCount:
          type: integer
          example: 0
        promptTokensDetails:
          type: array
          items:
            $ref: '#/components/schemas/GeminiTokenDetail'
    GeminiPart:
      type: object
      description: A part can contain text or inline data.
      oneOf:
        - type: object
          required:
            - text
          properties:
            text:
              type: string
              example: Hello!
        - type: object
          required:
            - inlineData
          properties:
            inlineData:
              $ref: '#/components/schemas/GeminiInlineData'
    GeminiCandidate:
      type: object
      properties:
        content:
          $ref: '#/components/schemas/GeminiContent'
        finishReason:
          type: string
          example: STOP
        index:
          type: integer
          example: 0
        safetyRatings:
          type: array
          items:
            $ref: '#/components/schemas/GeminiSafetyRating'
    GeminiPromptFeedback:
      type: object
      properties:
        safetyRatings:
          type: array
          items:
            $ref: '#/components/schemas/GeminiSafetyRating'
    GeminiTokenDetail:
      type: object
      properties:
        modality:
          type: string
          example: TEXT
        tokenCount:
          type: integer
          example: 15
    GeminiInlineData:
      type: object
      required:
        - mimeType
        - data
      properties:
        mimeType:
          type: string
          example: image/png
        data:
          type: string
          description: Base64-encoded data.
          example: BASE64_ENCODED_IMAGE
    GeminiSafetyRating:
      type: object
      properties:
        category:
          type: string
          example: HARM_CATEGORY_DANGEROUS_CONTENT
        probability:
          type: string
          example: NEGLIGIBLE
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: API Key
      description: |-
        All API endpoints require Bearer Token authentication.

        Get your API Key:

        Visit the API Key Management Page to get your API Key

        Add it to the request header:

        ```
        Authorization: Bearer YOUR_API_KEY
        ```

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.