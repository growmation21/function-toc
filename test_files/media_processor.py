"""
Module for processing media files based on the AI Voice Trainer requirements.
Handles stripping audio from videos, transcribing, and segmenting audio by speakers.
"""

import logging
import os
from typing import List, Tuple, Dict, Optional
import wave
import contextlib
import numpy as np
from datetime import datetime, timedelta
import json

# Import for loading/saving settings
import os.path

from pyannote.audio import Pipeline
from pyannote.audio.pipelines.utils.hook import ProgressHook
import torch
import gc
import whisper
from pydub import AudioSegment
from src.logging_config import setup_logging

import audio_separator.separator as audio_separator

# Get logger for this module
logger = logging.getLogger(__name__)

# Path to settings file
SETTINGS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output", "settings.json")

# Flag to control if we should use mock data when ML models are not available
USE_MOCK_DATA = False   

# Try to import third-party libraries
try:
    from pydub import AudioSegment
except ImportError as e:
    logging.error(f"Required package not found: {e}")
    raise

# Try to import ML libraries but don't fail if they're missing
try:
    from pyannote.audio import Pipeline
    from pyannote.audio.pipelines.utils.hook import ProgressHook
    import torch
    import whisper
    ML_LIBS_AVAILABLE = True
except ImportError as e:
    logging.warning(f"ML libraries not available: {e}")
    logging.warning("Will use mock data for diarization and transcription")
    ML_LIBS_AVAILABLE = False

# Default settings for the application
DEFAULT_SETTINGS = {
    "gpu_index": -1,  # Default to CPU
    "min_audio_length": 1.0  # Default minimum audio segment length in seconds
}

def load_settings():
    """Load user settings from the settings file"""
    # Start with default settings
    settings = DEFAULT_SETTINGS.copy()
    
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r') as f:
                # Update defaults with saved settings
                user_settings = json.load(f)
                settings.update(user_settings)
                return settings
        except Exception as e:
            logging.error(f"Error loading settings: {e}")
    
    return settings

def save_settings(settings):
    """Save user settings to the settings file"""
    try:
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
        with open(SETTINGS_FILE, 'w') as f:
            json.dump(settings, f, indent=2)
        return True
    except Exception as e:
        logging.error(f"Error saving settings: {e}")
        return False

def get_available_devices():
    """
    Get a list of all available processing devices (CPU and GPUs)
    
    Returns:
        List of device information dictionaries with name, index, and type
    """
    devices = []
    
    # Always add CPU as a fallback option
    devices.append({
        "name": "CPU",
        "index": -1,
        "type": "cpu"
    })
    
    if not ML_LIBS_AVAILABLE:
        return devices
    
    try:
        # Attempt to detect CUDA with a timeout mechanism to prevent hanging
        import threading
        import concurrent.futures
        
        def check_cuda():
            """Helper function to check CUDA availability with potential for timeout"""
            try:
                if torch.cuda.is_available():
                    gpu_count = torch.cuda.device_count()
                    logging.info(f"Found {gpu_count} CUDA-enabled GPUs")
                    
                    device_list = []
                    for i in range(gpu_count):
                        try:
                            gpu_name = torch.cuda.get_device_name(i)
                            device_list.append({
                                "name": f"{gpu_name}",
                                "index": i,
                                "type": "gpu"
                            })
                        except Exception as e:
                            logging.warning(f"Error getting info for GPU {i}: {e}")
                    
                    return device_list
                else:
                    logging.info("No CUDA-enabled GPUs available")
                    return []
            except Exception as e:
                logging.error(f"Error in CUDA detection: {e}")
                return []
        
        # Use a timeout to prevent hanging
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(check_cuda)
            try:
                cuda_devices = future.result(timeout=5)  # 5 second timeout
                devices.extend(cuda_devices)
            except concurrent.futures.TimeoutError:
                logging.error("GPU detection timed out after 5 seconds. Defaulting to CPU only.")
            except Exception as e:
                logging.error(f"Error during GPU detection: {e}")
    
    except Exception as e:
        logging.error(f"Error getting available devices: {e}")
        logging.info("Falling back to CPU-only mode")
    
    return devices

def get_device(device_index=None):
    """
    Get the specified device for ML processing (CUDA/GPU if available, otherwise CPU)
    
    Args:
        device_index: Index of the GPU to use, or None to use settings or autodetect
    
    Returns:
        torch.device: The device to use for ML processing
    """
    if not ML_LIBS_AVAILABLE:
        return None
    
    # If no device specified, check settings
    if device_index is None:
        settings = load_settings()
        device_index = settings.get("gpu_index")
        
    try:
        # Check if a specific GPU was requested
        if device_index is not None and device_index >= 0:
            if torch.cuda.is_available() and device_index < torch.cuda.device_count():
                gpu_name = torch.cuda.get_device_name(device_index)
                logging.info(f"Using selected GPU {device_index}: {gpu_name}")
                return torch.device(f"cuda:{device_index}")
            else:
                logging.warning(f"Requested GPU {device_index} not available")
        
        # Fallback to auto-detection
        if torch.cuda.is_available():
            logging.info(f"CUDA is available! Using GPU: {torch.cuda.get_device_name(0)}")
            return torch.device("cuda")
        else:
            logging.info("CUDA is not available. Using CPU.")
            return torch.device("cpu")
    except Exception as e:
        logging.error(f"Error setting up device: {e}")
        logging.info("Falling back to CPU due to initialization error")
        return torch.device("cpu")

# Initialize the models (lazy loading)
_diarization_pipeline = None
_whisper_model = None

# Load settings and get optimal device
_settings = load_settings()
_device = get_device(_settings.get("gpu_index"))

def reload_device():
    """Reload the device based on current settings. Call this after settings change."""
    global _settings, _device
    _settings = load_settings()
    _device = get_device(_settings.get("gpu_index"))
    
    # Reset models to force them to reload with the new device
    global _diarization_pipeline, _whisper_model
    _diarization_pipeline = None
    _whisper_model = None
    logging.info(f"Device reloaded: {_device}")
    return _device

def get_diarization_pipeline():
    """Lazily load the diarization pipeline or return None if not available"""
    global _diarization_pipeline
    if not ML_LIBS_AVAILABLE:
        logging.warning("ML libraries not available, cannot load diarization pipeline")
        return None
        
    if _diarization_pipeline is None:
        try:
            # Load user settings to check for GPU preference
            settings = load_settings()
            device_index = settings.get("gpu_index")
            device = get_device(device_index)
            
            # Note: Users need to get their own authentication token from HuggingFace
            _diarization_pipeline = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                use_auth_token="YOUR_HUGGING_FACE_TOKEN_HERE"
            )
              # Move pipeline to GPU if available
            try:
                if device and device.type == "cuda":
                    logging.info(f"Moving diarization pipeline to {device}")
                    _diarization_pipeline.to(device)
            except Exception as e:
                logging.warning(f"Failed to move diarization pipeline to {device}: {e}")
                logging.info("Continuing with CPU processing")
        except Exception as e:
            logging.error(f"Failed to load diarization pipeline: {e}")
            logging.error("Please set HUGGINGFACE_TOKEN environment variable with a valid token")
            return None
    return _diarization_pipeline

def get_whisper_model():
    """Lazily load the Whisper model or return None if not available"""
    global _whisper_model
    if not ML_LIBS_AVAILABLE:
        logging.warning("ML libraries not available, cannot load whisper model")
        return None
        
    if _whisper_model is None:
        try:
            # Load user settings to check for GPU preference
            settings = load_settings()
            device_index = settings.get("gpu_index")
            device = get_device(device_index)
            
            # Load the model with the specified device (GPU if available)
            try:
                # For Whisper, we need a string representation of the device
                if device and device.type == "cuda":
                    if ":" in str(device):
                        # If specific GPU index is requested (cuda:1, cuda:2, etc.)
                        device_str = str(device)
                    else:
                        # Default to cuda:0 if just "cuda" is specified
                        device_str = "cuda"
                else:
                    device_str = "cpu"
                
                logging.info(f"Loading Whisper model on {device_str}")
                _whisper_model = whisper.load_model("tiny.en", device=device_str)
            except Exception as e:
                logging.warning(f"Failed to load Whisper model on preferred device: {e}")
                logging.info("Falling back to CPU for Whisper model")
                _whisper_model = whisper.load_model("tiny.en", device="cpu")
        except Exception as e:
            logging.error(f"Failed to load whisper model: {e}")
            return None
    return _whisper_model

def is_video_file(file_path: str) -> bool:
    """Check if the file is a video file"""
    return file_path.lower().endswith(('.mp4', '.mov', '.avi', '.mkv'))

def is_audio_file(file_path: str) -> bool:
    """Check if the file is an audio file"""
    return file_path.lower().endswith(('.wav', '.mp3', '.aac', '.flac', '.m4a'))

def create_output_directories(base_path: str, media_file: str) -> Tuple[str, str, str, str]:
    """Create necessary output directories for processing a media file"""
    # Get base filename without extension and remove any UUID prefix if present
    base_filename = os.path.basename(media_file)
    # Remove extension
    base_filename = os.path.splitext(base_filename)[0]
    # Remove any UUID prefix pattern (e.g., 1234-5678-90ab_filename)
    if len(base_filename) > 40 and '_' in base_filename:
        base_filename = base_filename.split('_', 1)[1]
        
    trans_dir = os.path.join(base_path, "Transcription_Block", base_filename)
    audio_dir = os.path.join(base_path, "Audio_Block", base_filename) 
    thumb_dir = os.path.join(base_path, "Thumbnail_Block", base_filename)
    stem_dir = os.path.join(base_path, "STEM_Block", base_filename)
    
    os.makedirs(trans_dir, exist_ok=True)
    os.makedirs(audio_dir, exist_ok=True)
    os.makedirs(thumb_dir, exist_ok=True)
    os.makedirs(stem_dir, exist_ok=True)
    
    return trans_dir, audio_dir, thumb_dir, stem_dir

def strip_audio_from_video(video_path: str) -> Optional[str]:
    """
    Extract audio from a video file and save as WAV
    
    Args:
        video_path: Path to the video file
        
    Returns:
        Path to the extracted audio file or None if failed
    """
    if not is_video_file(video_path):
        return None
        
    try:
        # Create output directory
        output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
                                  "output", "audio_extracts")
        os.makedirs(output_dir, exist_ok=True)
          # Generate output filename
        # Get base name without any UUID prefix
        base_name = os.path.splitext(os.path.basename(video_path))[0]
        # Remove any UUID prefix if present (assuming UUID_filename pattern)
        if len(base_name) > 40 and '_' in base_name:
            base_name = base_name.split('_', 1)[1]
        
        output_path = os.path.join(output_dir, f"{base_name}.wav")
        
        # Extract audio using ffmpeg
        import subprocess
        cmd = [
            'ffmpeg', '-i', video_path, 
            '-vn', '-acodec', 'pcm_s16le', 
            '-ar', '44100', '-ac', '1', 
            output_path, '-y', '-loglevel', 'error'
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
        
        if os.path.exists(output_path):
            logging.info(f"Extracted audio to {output_path}")
            return output_path
        else:
            logging.error(f"Failed to extract audio from {video_path}")
            return None
            
    except Exception as e:
        logging.error(f"Error extracting audio from {video_path}: {e}")
        return None

def extract_thumbnail(video_path: str, timestamp: float, output_path: str) -> bool:
    """
    Extract a thumbnail from video at specific timestamp
    
    Args:
        video_path: Path to the video file
        timestamp: Time in seconds to extract the frame from
        output_path: Path to save the thumbnail
        
    Returns:
        True if successful, False otherwise
    """
    try:
        import subprocess
        cmd = [
            'ffmpeg', '-ss', str(timestamp), 
            '-i', video_path, 
            '-vframes', '1', '-q:v', '2', 
            output_path, '-y', '-loglevel', 'error'
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
        return os.path.exists(output_path)
    except Exception as e:
        logging.error(f"Error extracting thumbnail: {e}")
        return False

def format_timestamp(seconds: float) -> str:
    """Convert seconds to HH:MM:SS.FF format"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    frames = int((seconds % 1) * 100)  # Convert decimal part to frames (100ths of a second)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{frames:02d}"

def get_audio_duration(audio_path: str) -> float:
    """Get the duration of a WAV file"""
    try:
        with contextlib.closing(wave.open(audio_path, 'r')) as f:
            frames = f.getnframes()
            rate = f.getframerate()
            duration = frames / float(rate)
            return duration
    except Exception as e:
        logging.error(f"Failed to get audio duration: {e}")
        return 0

def extract_segment(audio_path: str, start_time: float, end_time: float) -> str:
    """
    Extract a segment from audio file and save it temporarily
    
    Args:
        audio_path: Path to the audio file
        start_time: Start time in seconds
        end_time: End time in seconds
        
    Returns:
        Path to the temporary segment file
    """
    try:
        audio = AudioSegment.from_file(audio_path)
        segment = audio[start_time*1000:end_time*1000]  # Convert to milliseconds
        
        # Create temp directory
        temp_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "temp")
        os.makedirs(temp_dir, exist_ok=True)
          # Generate a descriptive name based on time range
        start_ms = int(start_time * 1000)
        end_ms = int(end_time * 1000)
        temp_path = os.path.join(temp_dir, f"temp_segment_{start_ms}_{end_ms}.wav")
        
        segment.export(temp_path, format="wav")
        return temp_path
    except Exception as e:
        logging.error(f"Error extracting segment: {e}")
        raise

def transcribe_segment(audio_path: str) -> str:
    """
    Transcribe an audio segment using Whisper
    
    Args:
        audio_path: Path to the audio segment
        
    Returns:
        Transcribed text
    """
    try:
        if ML_LIBS_AVAILABLE:
            model = get_whisper_model()
            if model:
                # Whisper model is already configured to use GPU if available
                result = model.transcribe(audio_path)
                text = result["text"].strip()
            else:
                # Fall back to mock if model couldn't be loaded
                text = mock_transcribe(audio_path)
        else:
            # Use mock transcription if ML libs aren't available
            text = mock_transcribe(audio_path)
        
        # Clean up temporary file
        if os.path.exists(audio_path) and "temp_segment" in audio_path:
            os.remove(audio_path)
            
        return text
    except Exception as e:
        logging.error(f"Error transcribing segment: {e}")
        return mock_transcribe(audio_path) if USE_MOCK_DATA else ""

def mock_diarization(audio_path):
    """
    Create mock diarization data for demo purposes when ML libraries aren't available
    
    Args:
        audio_path: Path to the audio file
    
    Returns:
        A simple object that mimics pyannote.audio diarization output structure
    """
    logging.info(f"Creating mock diarization data for {audio_path}")
    
    # Get audio duration
    duration = get_audio_duration(audio_path)
    if duration <= 0:
        duration = 60  # Default to 60 seconds if we can't determine duration
    
    # Create mock segments with 2 speakers
    segments = []
    segment_duration = min(10, duration / 4)  # Create segments of 10 seconds or less
    current_time = 0
    speaker_id = 0
    
    class MockSegment:
        def __init__(self, start, end, speaker):
            self.start = start
            self.end = end
            self.speaker = speaker
    
    class MockDiarization:
        def __init__(self, segments):
            self.segments = segments
            
        def itertracks(self, yield_label=False):
            for segment in self.segments:
                if yield_label:
                    yield segment, None, f"speaker_{segment.speaker}"
                else:
                    yield segment, None
    
    # Create alternating speaker segments
    while current_time < duration:
        end_time = min(current_time + segment_duration, duration)
        segments.append(MockSegment(current_time, end_time, speaker_id % 2))
        current_time = end_time
        speaker_id += 1
        
        # Add a small gap between segments
        current_time += 0.5
    
    return MockDiarization(segments)

def mock_transcribe(audio_segment):
    """
    Create mock transcription when Whisper is not available
    
    Args:
        audio_segment: Path to audio segment
        
    Returns:
        Mock transcription text
    """
    sample_texts = [
        "This is a sample transcription for demonstration purposes.",
        "The actual transcription requires the Whisper model to be installed.",
        "Please install the required ML dependencies to get real transcriptions.",
        "This is just placeholder text for testing the application flow.",
        "In a production environment, you would see the actual speech transcribed here."
    ]
    import random
    return random.choice(sample_texts)

def filter_segments_by_length(segments, min_length=None):
    """
    Filter segments by a minimum duration
    
    Args:
        segments: List of segment dictionaries
        min_length: Minimum length in seconds (if None, uses setting from settings.json)
        
    Returns:
        List of segments that meet the minimum length criteria
    """
    # If no minimum length provided, load from settings
    if min_length is None:
        settings = load_settings()
        min_length = settings.get('min_audio_length', DEFAULT_SETTINGS['min_audio_length'])
    
    # Ensure min_length is a float
    min_length = float(min_length)
    
    filtered_segments = []
    for segment in segments:
        # Calculate duration from start and end times
        duration = segment.get('end_seconds', 0) - segment.get('start_seconds', 0)
        
        # Add a duration field to the segment
        segment['duration'] = duration
        
        # Mark if segment meets minimum length requirement
        segment['filtered'] = duration < min_length
        
        # If segment meets minimum length, add to filtered list
        if duration >= min_length:
            filtered_segments.append(segment)
    
    return filtered_segments

def filter_speakers_by_segments(speakers_dict, min_length=None):
    """
    Filter speakers based on if they have any segments meeting the minimum length
    
    Args:
        speakers_dict: Dictionary of speaker_id -> segments list
        min_length: Minimum length in seconds (if None, uses setting from settings.json)
        
    Returns:
        Dictionary of speakers who have at least one segment meeting the minimum length
    """
    if min_length is None:
        settings = load_settings()
        min_length = settings.get('min_audio_length', DEFAULT_SETTINGS['min_audio_length'])
    
    min_length = float(min_length)
    filtered_speakers = {}
    
    for speaker_id, segments in speakers_dict.items():
        # Filter segments for this speaker
        filtered_segments = filter_segments_by_length(segments, min_length)
        
        # If there are any segments meeting the criteria, include this speaker
        if filtered_segments:
            filtered_speakers[speaker_id] = filtered_segments
    
    return filtered_speakers

def process_media_files(file_paths: List[str]) -> Dict:
    """
    Process media files - extract audio from videos if needed,
    transcribe and segment the audio by speaker
    
    Args:
        file_paths: List of paths to media files
        
    Returns:
        Dictionary with processing results
    """
    results = {
        "processed": 0,
        "failed": 0,
        "files": {}
    }
    
    # Check if ML libraries are available
    if not ML_LIBS_AVAILABLE and not USE_MOCK_DATA:
        logging.error("ML libraries not available and mock data is disabled. Cannot process files.")
        return {
            "processed": 0,
            "failed": len(file_paths),
            "error": "Required ML libraries not available. Install torch, pyannote.audio, and whisper."
        }
    
    # Create outputs directory
    output_root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")
    os.makedirs(output_root, exist_ok=True)
    
    # Create processing directory
    processing_root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "processing")
    os.makedirs(processing_root, exist_ok=True)
    
    audio_files = []
    video_to_audio_map = {}
    
    # Validate all files first
    valid_files = []
    for file_path in file_paths:
        if not file_path or not os.path.exists(file_path):
            logging.error(f"Invalid file path: {file_path}")
            results["failed"] += 1
            continue
        valid_files.append(file_path)
    
    if not valid_files:
        logging.error("No valid files provided for processing")
        return results
    
    logging.info(f"Starting to process {len(valid_files)} valid files")
    
    # Step 1: Extract audio from videos if needed (R2.1)
    for file_path in valid_files:
        try:
            if is_video_file(file_path):
                logging.info(f"Extracting audio from video: {file_path}")
                audio_path = strip_audio_from_video(file_path)
                if audio_path:
                    audio_files.append(audio_path)
                    video_to_audio_map[audio_path] = file_path
                    logging.info(f"Successfully extracted audio to: {audio_path}")
                else:
                    logging.error(f"Failed to extract audio from: {file_path}")
                    results["failed"] += 1
            elif is_audio_file(file_path):
                logging.info(f"Adding audio file for processing: {file_path}")
                audio_files.append(file_path)
            else:
                logging.warning(f"Skipping unsupported file type: {file_path}")
                results["failed"] += 1
        except Exception as e:
            logging.error(f"Error processing file {file_path}: {str(e)}")
            results["failed"] += 1
            continue
    
    # Step 2-5: Process each audio file (R2.2 - R2.5)
    for audio_path in audio_files:
        try:
            logging.info(f"Processing {audio_path}...")
            
            # Get the corresponding video file if exists
            video_path = video_to_audio_map.get(audio_path)
            
            # Create output directories
            trans_dir, audio_dir, thumb_dir, stem_dir = create_output_directories(
                processing_root, os.path.basename(audio_path))
            
            # Initialize data for this file
            file_data = {
                "audio_path": audio_path,
                "video_path": video_path,
                "segments": [],
                "speakers": {}
            }
            
            # Get audio duration
            duration = get_audio_duration(audio_path)
            file_data["duration"] = duration
            
            # Load user settings for GPU preference
            settings = load_settings()
            device_index = settings.get("gpu_index")
            device = get_device(device_index)
            
            # Process with pyannote.audio pipeline for speaker diarization (R2.2)
            diarization_pipeline = get_diarization_pipeline()
            if diarization_pipeline:
                try:
                    with ProgressHook() as hook:
                        # Get the current device type
                        device_type = device.type if device else 'CPU'
                        logging.info(f"Running diarization on {device_type}")
                        diarization = diarization_pipeline(audio_path, hook=hook)
                except Exception as e:
                    logging.error(f"Error during diarization: {e}")
                    logging.warning("Falling back to mock diarization due to error")
                    diarization = mock_diarization(audio_path)
            else:
                # Fallback to mock diarization
                diarization = mock_diarization(audio_path)
            
            # Process each speech turn
            for turn, _, speaker in diarization.itertracks(yield_label=True):
                try:
                    # Extract and transcribe the segment (R2.2)
                    segment_path = extract_segment(audio_path, turn.start, turn.end)
                    transcribed_text = transcribe_segment(segment_path)
                    
                    # Format timestamps
                    start_time = format_timestamp(turn.start)
                    end_time = format_timestamp(turn.end)
                      # Generate clean filename for both audio and transcription
                    # Format: speaker_HHMMSS-HHMMSS
                    start_clean = start_time.replace(':', '').replace('.', '')
                    end_clean = end_time.replace(':', '').replace('.', '')
                    segment_filename = f"{speaker}_{start_clean}-{end_clean}"
                    
                    # Save the audio segment using ffmpeg (R2.3)
                    output_audio = os.path.join(audio_dir, f"{segment_filename}.wav")
                    try:
                        import subprocess
                        cmd = [
                            'ffmpeg', '-i', audio_path, 
                            '-ss', str(turn.start), '-to', str(turn.end), 
                            '-c:a', 'pcm_s16le', '-ar', '44100', '-ac', '1', 
                            output_audio, '-y', '-loglevel', 'error'
                        ]
                        subprocess.run(cmd, check=True, capture_output=True)
                    except Exception as e:
                        logging.error(f"Error saving audio segment: {e}")
                        continue
                    
                    # Extract thumbnail if we have a video source (R2.5)
                    thumbnail_path = None
                    if video_path or is_video_file(audio_path):
                        source_video = video_path or audio_path
                        thumbnail_path = os.path.join(thumb_dir, f"{segment_filename}.jpg")
                        extract_thumbnail(source_video, turn.start, thumbnail_path)
                    
                    # Calculate segment duration
                    duration = turn.end - turn.start
                    
                    # Load minimum length setting
                    settings = load_settings()
                    min_length = settings.get('min_audio_length', DEFAULT_SETTINGS['min_audio_length'])
                    
                    # Create segment data
                    segment = {
                        "speaker": speaker,
                        "start": start_time,
                        "start_seconds": turn.start,
                        "end": end_time,
                        "end_seconds": turn.end,
                        "duration": duration,
                        "filtered": duration < min_length,
                        "text": transcribed_text,
                        "audio_path": output_audio,
                        "thumbnail_path": thumbnail_path
                    }
                    file_data["segments"].append(segment)
                    
                    # Group by speaker (only add to speakers if it meets minimum length)
                    if speaker not in file_data["speakers"]:
                        file_data["speakers"][speaker] = []
                    
                    # Only add to speaker collection if it meets minimum length
                    if not segment["filtered"]:
                        file_data["speakers"][speaker].append(segment)
                    
                    # Save transcription with timestamp and speaker info (R2.4)
                    trans_file = os.path.join(trans_dir, f"{segment_filename}.txt")
                    with open(trans_file, "w", encoding="utf-8") as f:
                        f.write(f"{speaker}|{start_time} - {end_time}|{transcribed_text}")
                except Exception as e:
                    logging.error(f"Error processing segment: {e}")
                    continue
            
            # Save a metadata JSON file for this audio
            metadata_file = os.path.join(os.path.dirname(trans_dir), f"{os.path.basename(audio_path)}_metadata.json")
            with open(metadata_file, "w", encoding="utf-8") as f:
                json.dump({
                    "file_path": audio_path,
                    "video_path": video_path,
                    "duration": duration,
                    "segments_count": len(file_data["segments"]),
                    "speakers_count": len(file_data["speakers"])
                }, f, indent=2)
            
            # Add to results
            results["processed"] += 1
            results["files"][audio_path] = {
                "segments_count": len(file_data["segments"]),
                "speakers_count": len(file_data["speakers"]),
                "duration": duration
            }
            
        except Exception as e:
            logging.error(f"Error processing file {audio_path}: {e}")
            results["failed"] += 1
            continue
    
    # Save overall processing results
    results_file = os.path.join(output_root, "processing_results.json")
    with open(results_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    
    gc.collect() # Invoke Python's garbage collector
    torch.cuda.empty_cache() # Clear PyTorch's CUDA cache

    return results

def process_audio_stems(audio_path: str, output_dir: str = None) -> Dict:
    """
    Process audio file with audio-separator to separate stems
    
    Args:
        audio_path: Path to the audio file
        output_dir: Optional directory to save stems (defaults to STEM_Block)
        
    Returns:
        Dictionary with information about the processed stems
    """
    try:
        import audio_separator  #(should be installed as editable package)
        import sys
        import os
        import enum
        
        # Add the stem_processing path to sys.path
        # stem_processing_path = "m:\\aquired\\code\\stem_processing"
        # if stem_processing_path not in sys.path:
        #     sys.path.append(stem_processing_path)
        
        # Create a simple LoggingLevel enum if we can't import it
        class LoggingLevel(enum.Enum):
            DEBUG = "DEBUG"
            INFO = "INFO"
            WARNING = "WARNING"
            ERROR = "ERROR"
            CRITICAL = "CRITICAL"
        
        # Try importing the Separator
        try:
            # Try the direct path from our findings
            from audio_separator.separator import Separator
            #from stem_processing.audio_separator.separator.separator import Separator
            logging.info("Imported Separator from audio_separator.separator.separator (Try 1)")
        except ImportError:
            try:
                # First try to import from the editable install path
                from audio_separator.separator.separator import Separator
                logging.info("Imported Separator from audio_separator.separator.separator (Try 2)")
            except ImportError:
                try:
                    # Try the root-level import
                    from audio_separator.separator import Separator
                    logging.info("Imported Separator from audio_separator.separator (Try 3)")
                except ImportError:
                    logging.error("Failed to import Separator. Check audio-separator installation.")
                    raise ImportError("Could not import Separator from any known location")
                    
        except ImportError as e:
            logging.error(f"Error importing audio-separator: {e}")
            return {"success": False, "error": f"audio-separator not available: {str(e)}"}
        
        # Get base filename without extension
        base_filename = os.path.splitext(os.path.basename(audio_path))[0]
        logging.info("Base filename for audio processing: " + base_filename)
        
        # If no output directory specified, create one in STEM_Block
        if not output_dir:
            processing_root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "processing")
            output_dir = os.path.join(processing_root, "STEM_Block", base_filename)
            os.makedirs(output_dir, exist_ok=True)
            
        logging.info(f"Processing audio stems for {audio_path} to {output_dir}")
        
        # Create a separator with default settings
        separator = Separator(
            #log_level="DEBUG",  # Using string instead of enum value for compatibility
            log_formatter="simple",
        )
        
        # Load settings to get the processing device
        settings = load_settings()
        logging.info("Loaded settings for audio processing")
        device_index = settings.get("gpu_index")
        logging.info("Loaded settings for audio processing")
        # Ensure device_index is an integer
        if device_index is not None:
            try:
                device_index = int(device_index)
                if device_index >= 0:
                    device_str = f"cuda:{device_index}" if torch.cuda.is_available() and device_index < torch.cuda.device_count() else "cpu"
                    logging.info("Using specified GPU index: " + device_str)
                    use_cuda = True
                else:
                    device_str = "cpu"
                    use_cuda = False
                logging.info(f"Using device {device_str} for stem separation")
            except (ValueError, TypeError):
                # If conversion to int fails, fall back to CPU
                device_str = "cpu"
                use_cuda = False
                logging.warning(f"Invalid GPU index: {device_index}, falling back to CPU")
        else:
            device_str = "cuda:0" if torch.cuda.is_available() else "cpu"
            use_cuda = "cuda" in device_str
        
        # First initialize the separator with the right parameters
        # Process the file with default settings (separates into vocals and accompaniment)
        # Return path format will be: {output_dir}/{filename}/{filename}_{stem}.wav
        
        # Set the model parameters correctly - htdemucs is a demucs model
        demucs_params = {
            "shifts": int(0),  # Use 0 for faster processing (default is 2)
            "overlap": float(0.25),  # Use 0.25 for faster processing
            "segments_enabled": bool(True)
        }
        
        # Configure the separator with our settings
        separator = Separator(
            #log_level="DEBUG",  # Using string instead of enum value for compatibility
            log_formatter="simple",
            output_dir=output_dir,
            output_format="wav",
            use_autocast=False,  # Avoid potential CUDA errors
            demucs_params=demucs_params,
            #model_file_dir=os.path.join(stem_processing_path, "models")  # Specify model directory explicitly
            model_file_dir="src/temp/audio-separator-models"
        )
        
        try:
            # Load the model first (htdemucs is a predefined model name)
            logging.info("Loading htdemucs model...")
            separator.load_model(model_name="htdemucs", use_cuda=use_cuda)
            
            # Then separate the audio file (this method only takes the file path)
            logging.info("Starting audio separation...")
            result = separator.separate(audio_path)
            
            # Log success to help with debugging
            logging.info(f"Successfully processed audio with htdemucs model")
        except Exception as e:
            # Try with a different approach if the standard one fails
            logging.warning(f"Error with standard model loading: {e}")
            
            # Try with a more basic approach
            separator = Separator(
                #log_level="DEBUG",
                log_formatter="simple",
                output_dir=output_dir,
                output_format="wav"
            )
            
            # Try with a more generic model name
            logging.info("Attempting with generic model...")
            separator.load_model()
            logging.info("Starting audio separation with generic model...")
            result = separator.separate(audio_path)
        
        # Get paths to generated stems
        stem_paths = {}
        logging.info("Processing stems from separation result")
        
        # Result is a list of file paths, not a dictionary
        if result and isinstance(result, list):
            for stem_path in result:
                # Extract stem name from filename (e.g., 'vocals.wav' or 'filename_vocals.wav')
                stem_name = os.path.splitext(os.path.basename(stem_path))[0]
                logging.info("Processing stem: " + stem_name)
                # Remove base filename if it's included in the stem name
                base_name = os.path.splitext(os.path.basename(audio_path))[0]
                stem_name = stem_name.replace(f"{base_name}_", "")
                
                if os.path.exists(stem_path):
                    # Use relative paths for easier URL generation
                    rel_path = os.path.relpath(stem_path, os.path.dirname(os.path.dirname(output_dir)))
                    stem_paths[stem_name] = rel_path
                    logging.info(f"Generated {stem_name} stem: {stem_path}")
        else:
            logging.error("No stems were generated or separator.separate() did not return a list")
        
        return {
            "success": len(stem_paths) > 0,
            "audio_path": audio_path,
            "output_dir": output_dir,
            "stems": stem_paths
        }
        
    except Exception as e:
        logging.error(f"Error processing audio stems: {str(e)}")
        return {"success": False, "error": str(e)}

def process_segment_stems(segment_data: Dict) -> Dict:
    """
    Process audio stems for a specific segment
    
    Args:
        segment_data: Dictionary with segment information
        
    Returns:
        Updated segment data with stem information
    """
    try:
        audio_path = segment_data.get("audio_path")
        if not audio_path:
            return segment_data
            
        # Convert from relative to absolute path if needed
        if not os.path.isabs(audio_path):
            # First check if file exists in the processing directory
            processing_root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            
            # Try to find the file in the processing directory
            if audio_path.startswith('audio/'):
                # Strip the 'audio/' prefix
                rel_path = audio_path[6:]
                abs_path = os.path.join(processing_root, 'Audio_Block', rel_path)
                if os.path.exists(abs_path):
                    audio_path = abs_path
            
            if not os.path.exists(audio_path):
                return {"success": False, "error": f"Audio file not found: {audio_path}"}
        
        # Process the stems
        stem_result = process_audio_stems(audio_path)
        
        # Add stem information to the segment data
        segment_data['stems'] = stem_result.get('stems', {})
        segment_data['stem_success'] = stem_result.get('success', False)
        
        return segment_data
        
    except Exception as e:
        logging.error(f"Error processing segment stems: {str(e)}")
        segment_data['stem_error'] = str(e)
        segment_data['stem_success'] = False
        return segment_data
