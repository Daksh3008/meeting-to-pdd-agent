# src/classification/classifier.py
"""
Content Classification module with rule-based and LLM-based classification.

Identifies different types of content in meeting transcripts.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from ..core.llm_manager import LLMManager
from ..core.logger import get_logger

logger = get_logger(__name__)


class ContentType(Enum):
    """Content type classification."""

    PROCESS_STEP = "process_step"
    DECISION = "decision"
    EXCEPTION = "exception"
    BUSINESS_RULE = "business_rule"
    APPLICATION = "application"
    INPUT_OUTPUT = "input_output"
    META = "meta"
    CHATTER = "chatter"
    QUESTION = "question"
    CLARIFICATION = "clarification"


@dataclass
class ClassifiedSegment:
    """A segment with classification."""

    text: str
    start_time: float
    end_time: float
    speaker: Optional[str]
    content_type: ContentType
    confidence: float
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "text": self.text,
            "start": self.start_time,
            "end": self.end_time,
            "speaker": self.speaker,
            "content_type": self.content_type.value if isinstance(self.content_type, ContentType) else str(self.content_type),
            "confidence": self.confidence,
            "metadata": self.metadata,
        }


class ContentClassifier:
    """Classifies transcript segments using rule-based and LLM approaches."""

    def __init__(
        self,
        llm_manager: LLMManager,
        batch_size: int = 5,
    ):
        """
        Initialize content classifier.

        Args:
            llm_manager: LLM Manager instance
            batch_size: Number of segments to classify in each batch
        """
        self.llm_manager = llm_manager
        self.batch_size = batch_size

        logger.info(f"Initialized content classifier with batch size: {batch_size}")

    def classify(
        self,
        text: str,
        start_time: float = 0.0,
        end_time: float = 0.0,
        speaker: Optional[str] = None,
        use_llm: bool = True,
    ) -> ClassifiedSegment:
        """
        Classify a single text segment.

        Args:
            text: Text segment to classify
            start_time: Segment start time
            end_time: Segment end time
            speaker: Speaker name
            use_llm: Whether to use LLM classification

        Returns:
            ClassifiedSegment
        """
        if use_llm:
            try:
                return self._llm_classify(
                    text=text,
                    start_time=start_time,
                    end_time=end_time,
                    speaker=speaker,
                )
            except Exception as e:
                logger.warning(f"LLM classification failed, using rule-based: {e}")
                content_type, confidence = self._rule_based_classify(text)
        else:
            content_type, confidence = self._rule_based_classify(text)

        return ClassifiedSegment(
            text=text,
            start_time=start_time,
            end_time=end_time,
            speaker=speaker,
            content_type=content_type,
            confidence=confidence,
            metadata={"method": "rule_based_fallback"},
        )

    def classify_batch(
        self,
        segments: List[Dict[str, Any]],
        use_llm: bool = True,
        max_llm_calls: int = 60,
    ) -> List[ClassifiedSegment]:
        """
        Classify ALL segments using ONLY LLM (batched for efficiency).
        
        Strategy:
        - ALL segments go through LLM (no rule-based)
        - Batch multiple segments per call (longer portions)
        - Max 60 LLM calls total (1 per minute of meeting)
        - Example: 1,216 segments / 60 calls = ~20 segments per call

        Args:
            segments: List of segments with text, start, end, speaker
            use_llm: Whether to use LLM at all
            max_llm_calls: Maximum number of LLM calls allowed (default: 60)

        Returns:
            List of classified segments
        """
        total_segments = len(segments)
        
        if not segments:
            return []
        
        # Calculate optimal batch size
        # Meeting duration in minutes (capped at 60)
        meeting_duration_min = min(60, (segments[-1].get("end", 0) - segments[0].get("start", 0)) / 60)
        llm_budget = min(max_llm_calls, max(30, int(meeting_duration_min)))
        
        # Calculate segments per LLM call
        segments_per_call = max(1, total_segments // llm_budget)
        # Cap at 25 segments per call to avoid token limits
        segments_per_call = min(25, segments_per_call)
        
        # Further reduce batch size for slow providers (Ollama)
        active_provider = self.llm_manager.get_active_provider()
        if active_provider == "ollama":
            # Ollama is slow, process max 5 segments at a time to prevent timeouts
            segments_per_call = min(5, segments_per_call)
            logger.info(f"Reduced batch size for Ollama: {segments_per_call} segments per call")
        
        # Recalculate actual calls needed
        actual_calls_needed = (total_segments + segments_per_call - 1) // segments_per_call
        
        logger.info(f"Classifying {total_segments} segments using ONLY LLM")
        logger.info(f"Budget: {llm_budget} calls max, Processing: ~{segments_per_call} segments per call ({actual_calls_needed} calls total)")
        
        classified = []
        llm_calls_used = 0
        
        # Process segments in batches
        for i in range(0, total_segments, segments_per_call):
            if llm_calls_used >= llm_budget:
                logger.warning(f"LLM budget exhausted ({llm_budget} calls), stopping")
                break
            
            batch = segments[i:i+segments_per_call]
            batch_num = i // segments_per_call + 1
            
            try:
                logger.debug(f"Processing batch {batch_num}: segments {i+1} to {min(i+segments_per_call, total_segments)}")
                
                # Use LLM to classify this batch of segments
                batch_results = self._classify_batch_with_llm(batch, batch_num, total_segments)
                classified.extend(batch_results)
                llm_calls_used += 1
                
                logger.debug(f"Batch {batch_num} complete: {len(batch_results)} segments classified")
                
            except Exception as e:
                logger.error(f"Batch {batch_num} failed: {e}")
                # Create fallback classifications for failed batch
                for seg in batch:
                    classified.append(ClassifiedSegment(
                        text=seg["text"],
                        start_time=seg.get("start", 0.0),
                        end_time=seg.get("end", 0.0),
                        speaker=seg.get("speaker"),
                        content_type=ContentType.CHATTER,
                        confidence=0.5,
                        metadata={"method": "llm_fallback_error", "error": str(e)},
                    ))
        
        logger.info(f"Classification complete: {len(classified)}/{total_segments} segments, {llm_calls_used} LLM calls used")
        return classified

    def _llm_classify(
        self,
        text: str,
        start_time: float = 0.0,
        end_time: float = 0.0,
        speaker: Optional[str] = None,
    ) -> ClassifiedSegment:
        """
        Classify text using LLM.

        Args:
            text: Text segment to classify
            start_time: Segment start time
            end_time: Segment end time
            speaker: Speaker name

        Returns:
            ClassifiedSegment
        """
        prompt = f"""Classify the following transcript segment into one of these content types:

- process_step: Describes a process, workflow, or step-by-step actions
- decision: Contains conditional logic or decision points
- exception: Describes error handling or exception scenarios
- business_rule: States business rules, policies, or requirements
- application: Mentions systems, applications, or tools
- input_output: Describes data inputs or outputs
- meta: Meeting logistics, agenda items, action items
- chatter: General conversation, social talk, off-topic
- question: A question being asked
- clarification: Clarifying or explaining something

Respond with a JSON object in this exact format:
{{"category": "<one of the categories above>", "confidence": <0.0-1.0>, "reason": "<brief explanation>"}}

Transcript segment: "{text}"
"""

        try:
            response = self.llm_manager.generate_json(
                prompt=prompt,
                temperature=0.1,
            )

            category = response.get("category", "chatter").lower()
            confidence = float(response.get("confidence", 0.5))

            # Map to ContentType
            type_mapping = {
                "process_step": ContentType.PROCESS_STEP,
                "decision": ContentType.DECISION,
                "exception": ContentType.EXCEPTION,
                "business_rule": ContentType.BUSINESS_RULE,
                "application": ContentType.APPLICATION,
                "input_output": ContentType.INPUT_OUTPUT,
                "meta": ContentType.META,
                "chatter": ContentType.CHATTER,
                "question": ContentType.QUESTION,
                "clarification": ContentType.CLARIFICATION,
            }

            content_type = type_mapping.get(category, ContentType.CHATTER)

            return ClassifiedSegment(
                text=text,
                start_time=start_time,
                end_time=end_time,
                speaker=speaker,
                content_type=content_type,
                confidence=confidence,
                metadata={"method": "llm_individual"},
            )

        except Exception as e:
            logger.error(f"LLM classification failed: {e}")
            raise

    def _classify_batch_with_llm(self, batch: List[Dict[str, Any]], batch_num: int, total_segments: int) -> List[ClassifiedSegment]:
        """
        Classify a batch of multiple segments in a single LLM call.
        
        Args:
            batch: List of segments to classify together
            batch_num: Current batch number (for logging)
            total_segments: Total number of segments (for context)
            
        Returns:
            List of classified segments
        """
        # Build batch text with all segments
        batch_text = "\n\n".join([
            f"Segment {batch_num}-{i+1} [Start: {seg.get('start', 0):.1f}s, End: {seg.get('end', 0):.1f}s]:\n{seg['text']}" 
            for i, seg in enumerate(batch)
        ])
        
        prompt = f"""Classify each transcript segment below into one content type.

Content Types:
- process_step: Describes actions, workflow, steps (e.g., "click the button", "enter data")
- decision: Contains conditions, choices (e.g., "if approved", "choose option A")
- exception: Error handling (e.g., "if error occurs", "timeout handling")
- business_rule: Requirements, policies (e.g., "must be approved by manager")
- application: System mentions (e.g., "SAP system", "Salesforce")
- input_output: Data inputs/outputs (e.g., "enter username", "display results")
- meta: Meeting logistics (e.g., "let's schedule", "action items")
- chatter: General conversation
- question: Questions asked
- clarification: Explanations

Respond with a JSON array. Each object must have:
- "segment_index": number (0 to {len(batch)-1})
- "category": one of the types above
- "confidence": 0.0 to 1.0

Transcript Segments:
{batch_text}

JSON Response:"""

        try:
            response = self.llm_manager.generate_json(
                prompt=prompt,
                temperature=0.1,
            )
            
            # Process batch response
            batch_classifications = []
            
            if isinstance(response, list):
                for item in response:
                    if not isinstance(item, dict):
                        continue
                        
                    seg_index = item.get("segment_index", 0)
                    if not (0 <= seg_index < len(batch)):
                        continue
                    
                    seg = batch[seg_index]
                    category = item.get("category", "chatter").lower()
                    confidence = float(item.get("confidence", 0.5))
                    
                    # Map to ContentType
                    type_mapping = {
                        "process_step": ContentType.PROCESS_STEP,
                        "decision": ContentType.DECISION,
                        "exception": ContentType.EXCEPTION,
                        "business_rule": ContentType.BUSINESS_RULE,
                        "application": ContentType.APPLICATION,
                        "input_output": ContentType.INPUT_OUTPUT,
                        "meta": ContentType.META,
                        "chatter": ContentType.CHATTER,
                        "question": ContentType.QUESTION,
                        "clarification": ContentType.CLARIFICATION,
                    }
                    
                    content_type = type_mapping.get(category, ContentType.CHATTER)
                    
                    result = ClassifiedSegment(
                        text=seg["text"],
                        start_time=seg.get("start", 0.0),
                        end_time=seg.get("end", 0.0),
                        speaker=seg.get("speaker"),
                        content_type=content_type,
                        confidence=confidence,
                        metadata={"method": "llm_batch", "batch": batch_num},
                    )
                    batch_classifications.append(result)
            
            return batch_classifications
            
        except Exception as e:
            logger.error(f"Batch classification failed for batch {batch_num}: {e}")
            raise

    def _rule_based_classify(self, text: str) -> tuple:
        """
        Classify based on keyword matching.

        Args:
            text: Text to classify

        Returns:
            Tuple of (ContentType, confidence)
        """
        text_lower = text.lower().strip()
        
        # Process steps - verbs indicating actions/steps
        process_keywords = [
            "step", "first", "second", "third", "next", "then", "after that",
            "go to", "navigate", "click", "select", "enter", "input", "type",
            "process", "workflow", "procedure", "method", "how to"
        ]
        
        # Decisions - conditional words
        decision_keywords = [
            "if", "when", "condition", "otherwise", "else", "depends on",
            "decision", "choose", "option", "alternative", "either", "whether"
        ]
        
        # Exceptions - error words
        exception_keywords = [
            "error", "exception", "fail", "failed", "issue", "problem",
            "wrong", "incorrect", "invalid", "timeout", "crash", "bug"
        ]
        
        # Business rules - policy words
        business_keywords = [
            "rule", "policy", "requirement", "must", "shall", "should",
            "standard", "guideline", "regulation", "compliance"
        ]
        
        # Applications - system names
        app_keywords = [
            "system", "application", "software", "tool", "program", "app",
            "portal", "interface", "platform", "website"
        ]
        
        # Input/Output - data flow
        io_keywords = [
            "input", "output", "data", "field", "form", "screen", "display",
            "information", "details", "result", "value", "parameter"
        ]
        
        # Meta - meeting logistics
        meta_keywords = [
            "meeting", "agenda", "action item", "follow up", "discuss",
            "review", "update", "status", "summary", "schedule"
        ]
        
        # Questions - interrogation
        question_keywords = [
            "what", "when", "where", "who", "why", "how", "which",
            "any questions", "?", "question", "clarify", "confirm"
        ]
        
        # Check each category
        if any(keyword in text_lower for keyword in process_keywords):
            return ContentType.PROCESS_STEP, 0.8
        elif any(keyword in text_lower for keyword in decision_keywords):
            return ContentType.DECISION, 0.8
        elif any(keyword in text_lower for keyword in exception_keywords):
            return ContentType.EXCEPTION, 0.8
        elif any(keyword in text_lower for keyword in business_keywords):
            return ContentType.BUSINESS_RULE, 0.8
        elif any(keyword in text_lower for keyword in app_keywords):
            return ContentType.APPLICATION, 0.8
        elif any(keyword in text_lower for keyword in io_keywords):
            return ContentType.INPUT_OUTPUT, 0.8
        elif any(keyword in text_lower for keyword in meta_keywords):
            return ContentType.META, 0.8
        elif any(keyword in text_lower for keyword in question_keywords):
            return ContentType.QUESTION, 0.8
        
        # Default to chatter
        return ContentType.CHATTER, 0.6

    def get_content_summary(
        self,
        classified: List[ClassifiedSegment],
    ) -> Dict[str, Any]:
        """
        Get summary of classified content.

        Args:
            classified: List of classified segments

        Returns:
            Dictionary with content summary
        """
        summary = {
            "total_segments": len(classified),
            "content_distribution": {},
            "confidence_stats": {},
            "speaker_analysis": {},
        }

        # Content type distribution
        for segment in classified:
            content_type = segment.content_type.value
            if content_type not in summary["content_distribution"]:
                summary["content_distribution"][content_type] = 0
            summary["content_distribution"][content_type] += 1

        # Confidence statistics
        confidences = [s.confidence for s in classified]
        if confidences:
            summary["confidence_stats"] = {
                "average": sum(confidences) / len(confidences),
                "min": min(confidences),
                "max": max(confidences),
            }

        # Speaker analysis
        speakers = set()
        for segment in classified:
            if segment.speaker:
                speakers.add(segment.speaker)
        summary["speaker_analysis"] = {
            "total_speakers": len(speakers),
            "speaker_list": list(speakers),
        }

        return summary