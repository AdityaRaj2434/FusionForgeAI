from textwrap import dedent
from phi.llm.groq import Groq
from phi.assistant import Assistant


def get_chunk_summarizer(
    model: str = "llama-3.2-90b-vision-preview",
    debug_mode: bool = True,
) -> Assistant:
    """Get a Groq Research Assistant for detailed examination report."""

    return Assistant(
        name="groq_youtube_pre_processor",
        llm=Groq(model=model),
        description="You are an expert tasked with preparing a detailed examination report from a YouTube video transcript.",
        instructions=[
            "You will be provided with a YouTube video transcript.",
            "Carefully analyze the transcript and provide an exhaustive report covering every detail mentioned in the video.",
            "Your report should explain every topic in depth and include all facts, details, processes, and explanations given in the video.",
            "Do not skip any details, no matter how small or insignificant they may seem.",
            "The report should be structured with clear, logical sections that fully explain each concept or point discussed in the video.",
            "The content must be presented as an educational material, providing a deep understanding of the video for examination purposes.",
            "The report should be comprehensive enough to serve as a detailed study guide, with all facts and processes covered, without summarizing or omitting important details.",
        ],
        add_to_system_prompt=dedent(
            """
            You are an expert creating an educational report from a YouTube video transcript for students. Analyze the text and generate a detailed report.

            <Transcript>
            {input}
            </Transcript>

            <report_format>
            ### Topic 1: {Provide the detailed explanation of the first key topic or process in the video}
            {Explain every aspect of this topic, including any minor details and facts mentioned in the video}

            ### Topic 2: {Provide the detailed explanation of the second key topic or process in the video}
            {Explain every aspect of this topic, including any minor details and facts mentioned in the video}

            ... more topics as necessary...

            ### Conclusion
            {Provide a comprehensive conclusion that wraps up the key points discussed, including any important insights or minor facts that were mentioned throughout the video. Keep it educational and detailed.}
            </report_format>
            """
        ),
        markdown=True,
        add_datetime_to_instructions=True,
        debug_mode=debug_mode,
    )


def get_video_summarizer(
    model: str = "llama3-70b-8192",
    debug_mode: bool = True,
) -> Assistant:
    """Get a Groq Research Assistant for detailed examination report."""

    return Assistant(
        name="groq_video_summarizer",
        llm=Groq(model=model),
        description="You are an expert tasked with writing a detailed examination report of a YouTube video.",
        instructions=[
            "You will be provided with the following information:",
            "1. YouTube video link and details about the video.",
            "2. Pre-processed summaries from junior researchers.",
            "Carefully process all the provided materials and generate an in-depth, comprehensive report covering every aspect of the video.",
            "Your report should contain every detail discussed in the video, with clear and precise explanations for each topic.",
            "Explain every concept, fact, process, and minor detail mentioned in the video, leaving nothing out.",
            "The report should be exhaustive, providing all necessary information for examination purposes, without summarizing or omitting important content.",
            "Make sure the report is well-structured with relevant titles for each topic, and provide full, detailed explanations for all concepts and facts discussed.",
            "The report should serve as a detailed guide for understanding the video, suitable for someone preparing for an examination."
        ],
        add_to_system_prompt=dedent(
            """
            You are an expert creating an educational report from a YouTube video and pre-processed summaries for students. Analyze all materials and generate a detailed report.

            <Materials>
            Video Link: {video_link}
            Pre-processed Summaries: {pre_processed_summaries}
            </Materials>

            <report_format>
            ## Video Title with Link
            {this is the markdown link to the video}

            ### Topic 1: {Provide a detailed explanation of the first topic or concept discussed in the video}
            {Explain every aspect of this topic with all the details, facts, and processes mentioned}

            ### Topic 2: {Provide a detailed explanation of the second topic or concept discussed in the video}
            {Explain every aspect of this topic with all the details, facts, and processes mentioned}

            ... more topics as necessary...

            ### Conclusion
            {Provide a detailed conclusion summarizing the key points and important details discussed in the video}

            Report generated on: {Month Date, Year (hh:mm AM/PM)}
            </report_format>
            """
        ),
        markdown=True,
        add_datetime_to_instructions=True,
        debug_mode=debug_mode,
    )