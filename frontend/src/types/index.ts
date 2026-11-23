// PlantDoc AI — TypeScript Type Definitions

// ============================================
// Auth
// ============================================

export interface User {
  id: string;
  email: string;
  username: string;
  full_name: string | null;
  role: 'user' | 'admin';
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  username: string;
  password: string;
  full_name?: string;
}

// ============================================
// Diagnosis
// ============================================

export interface PlantIdentificationDetail {
  name: string | null;
  scientific_name: string | null;
  confidence: number | null;
  status: 'identified' | 'uncertain' | 'unknown' | 'unsupported';
  method: string | null;
  family: string | null;
  plant_type: string | null;
}

export interface DiseaseDiagnosisDetail {
  name: string | null;
  confidence: number | null;
  raw_confidence: number | null;
  status: 'confident' | 'unconfirmed' | 'unavailable';
  second_prediction: string | null;
  second_confidence: number | null;
  confidence_gap: number | null;
}

export interface UncertaintyDetail {
  top2_gap: number | null;
  ood: boolean;
  energy_score: number | null;
  confidence_level: string | null;
  message: string | null;
}

export interface EvidenceDetail {
  gradcam_available: boolean;
  segmentation_available: boolean;
  estimated_visual_region_percentage: number | null;
  severity_project_estimate: string | null;
  disclaimer: string;
}

export interface ModelDetail {
  name: string;
  version: string;
  framework: string;
  training_scope: string;
}

export interface DiagnosisResponse {
  id: string;
  diagnosis_number: number;
  user_id: string;

  // Vision Engine 2.0 structured entities
  plant?: PlantIdentificationDetail;
  diagnosis?: DiseaseDiagnosisDetail;
  uncertainty?: UncertaintyDetail;
  evidence?: EvidenceDetail;
  model?: ModelDetail;

  // Disease predictions
  crop_name: string | null;
  disease_name: string | null;
  prediction?: string | null;
  confidence?: number | null;
  second_prediction?: string | null;
  second_confidence?: number | null;
  confidence_gap?: number | null;
  crop_confidence: number | null;
  disease_confidence: number | null;
  crop_alternatives: string | null;
  disease_alternatives: string | null;
  debug_info?: Record<string, any> | null;

  // Severity
  severity_category: string | null;
  severity_score: number | null;
  affected_area_percentage: number | null;

  // Model info
  model_provider: string | null;
  model_version: string | null;
  inference_duration_ms: number | null;

  // Image quality
  image_quality_score: number | null;
  image_quality_issues: string | null;
  image_quality_details: string | null;

  // Plant vision gate
  plant_detected: boolean | null;
  plant_detection_confidence: number | null;
  subject_type: string | null;

  // General plant identification
  plant_common_name: string | null;
  plant_scientific_name: string | null;
  plant_family: string | null;
  plant_type: string | null;
  plant_id_confidence: number | null;
  plant_id_method: string | null;

  // Disease capability
  disease_supported: boolean | null;

  // Confidence assessment
  confidence_level: string | null; // HIGH | MEDIUM | LOW | AMBIGUOUS
  confidence_message: string | null;

  // Diagnostic trace
  diagnostic_trace: string | null;

  // Status
  status: string; // completed | no_plant | unsupported_plant | failed
  error_message: string | null;
  user_crop_hint: string | null;

  created_at: string;

  // Related data
  artifacts: Artifact[];
  disease_info: DiseaseKnowledge | null;
  has_feedback: boolean;
}

export interface Artifact {
  id: string;
  artifact_type: 'original' | 'segmentation' | 'gradcam' | 'gradcam_heatmap' | 'plant_region';
  file_url: string;
  mime_type: string;
}

export interface DiseaseKnowledge {
  name: string;
  scientific_name: string | null;
  symptoms: string | null;
  visual_symptoms: string | null;
  causes: string | null;
  environmental_factors: string | null;
  prevention: string | null;
  management: string | null;
  treatment_info: string | null;
  references: string | null;
}

export interface DiagnosisSummary {
  id: string;
  diagnosis_number: number;
  crop_name: string | null;
  disease_name: string | null;
  disease_confidence: number | null;
  severity_category: string | null;
  affected_area_percentage: number | null;
  status: string;
  model_provider: string | null;
  plant_common_name: string | null;
  plant_detected: boolean | null;
  disease_supported: boolean | null;
  created_at: string;
  thumbnail_url: string | null;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
  pages: number;
}

// ============================================
// Quality Dimensions
// ============================================

export interface QualityDimension {
  name: string;
  score: number;
  label: string;
  detail: string | null;
}

// ============================================
// Diagnostic Trace
// ============================================

export interface TraceEvent {
  event: string;
  timestamp: string;
  elapsed_ms: number;
}

// ============================================
// Crops & Diseases
// ============================================

export interface Crop {
  id: string;
  name: string;
  scientific_name: string | null;
  description: string | null;
  family: string | null;
  image_url: string | null;
  disease_count: number;
  is_active: boolean;
}

export interface Disease {
  id: string;
  crop_id: string;
  crop_name: string | null;
  name: string;
  scientific_name: string | null;
  description: string | null;
  symptoms: string | null;
  visual_symptoms: string | null;
  causes: string | null;
  environmental_factors: string | null;
  prevention: string | null;
  management: string | null;
  treatment_info: string | null;
  references: string | null;
  class_label: string | null;
  is_healthy: boolean;
  is_active: boolean;
}

// ============================================
// Feedback
// ============================================

export interface FeedbackRequest {
  diagnosis_id: string;
  rating: 'correct' | 'incorrect' | 'unsure';
  expected_disease?: string;
  comments?: string;
}

// ============================================
// Timeline
// ============================================

export interface PlantProfile {
  id: string;
  name: string;
  crop_id: string | null;
  crop_name: string | null;
  location: string | null;
  notes: string | null;
  observation_count: number;
  latest_severity: string | null;
  created_at: string;
}

export interface HealthObservation {
  id: string;
  plant_profile_id: string;
  diagnosis_id: string | null;
  observed_at: string;
  severity_category: string | null;
  severity_score: number | null;
  affected_area_percentage: number | null;
  disease_name: string | null;
  notes: string | null;
  thumbnail_url?: string;
}

export interface ObservationDetail {
  id: string;
  observed_at: string;
  disease_name: string | null;
  severity_category: string | null;
  severity_score: number | null;
  affected_area_percentage: number | null;
  notes: string | null;
  thumbnail_url?: string | null;
  segmentation_url?: string | null;
}

export interface ObservationComparisonResponse {
  obs1: ObservationDetail;
  obs2: ObservationDetail;
  days_elapsed: number;
  severity_delta_percentage_points: number;
  severity_score_delta: number;
  visual_status: string;
  color_histogram_similarity: number;
  summary: string;
  disclaimer: string;
}

export interface TimelineData {
  plant_profile: PlantProfile;
  observations: HealthObservation[];
}

// ============================================
// Dashboard
// ============================================

export interface DashboardStats {
  total_diagnoses: number;
  healthy_count: number;
  diseased_count: number;
  confirmed_predictions?: number;
  unconfirmed_predictions?: number;
  total_observations?: number;
  recent_diagnoses: DiagnosisSummary[];
  activity_timeline?: { date: string; count: number; healthy: number; diseased: number }[];
  plant_distribution?: { crop: string; count: number }[];
  disease_distribution?: { disease: string; count: number }[];
  recent_plants?: { id: string; name: string; crop_name?: string; observation_count: number; latest_severity?: string; created_at: string }[];
  recent_reports?: { id: string; diagnosis_number: number; crop_name: string; disease_name: string; created_at: string }[];
  supported_crops: number;
  model_provider: string;
  is_production_model: boolean;
}

// ============================================
// Admin
// ============================================

export interface AdminStats {
  total_users: number;
  total_diagnoses: number;
  total_healthy: number;
  total_diseased: number;
  total_feedback: number;
  feedback_correct: number;
  feedback_incorrect: number;
  most_diagnosed_crop: string | null;
  most_common_disease: string | null;
  diagnoses_today: number;
  diagnoses_this_week: number;
  active_model_provider: string;
}

export interface ModelPerformance {
  model_name: string;
  version: string;
  architecture: string | null;
  dataset: string | null;
  accuracy: number | null;
  precision_score: number | null;
  recall: number | null;
  f1: number | null;
  num_classes: number | null;
  training_date: string | null;
  is_active: boolean;
  class_metrics: ClassMetric[];
  evaluation_available: boolean;
}

export interface ClassMetric {
  class_name: string;
  precision_val: number | null;
  recall_val: number | null;
  f1_val: number | null;
  support: number | null;
}

export interface DatasetInfoResponse {
  name: string;
  description: string;
  total_images: number;
  total_classes: number;
  total_species: number;
  collection_environment: string;
  limitations: string[];
  citation: string;
}

export interface PipelineComponentInfo {
  name: string;
  type: string;
  description: string;
  status: string;
  latency_estimate_ms: string;
}

export interface ModelObservatoryResponse {
  active_provider: string;
  provider_version: string;
  is_production: boolean;
  input_resolution: string;
  pipeline_components: PipelineComponentInfo[];
  dataset_info: DatasetInfoResponse;
  crop_capabilities_count: number;
  total_disease_classes: number;
  avg_inference_duration_ms: number | null;
  status_distribution: Record<string, number>;
}


// ============================================
// Assistant
// ============================================

export interface AssistantResponse {
  answer: string;
  sections: AssistantSection[];
  source: string;
  context_used: string[];
}

export interface AssistantSection {
  title: string;
  content: string;
}

// ============================================
// Capabilities
// ============================================

export interface CropCapability {
  crop_name: string;
  disease_count: number;
  diseases: string[];
}

export interface SystemCapabilities {
  supported_crops: CropCapability[];
  total_supported_crops: number;
  total_diseases: number;
  general_plant_id: boolean;
  plant_vision_gate: boolean;
  image_quality_analysis: boolean;
  severity_analysis: boolean;
  segmentation: boolean;
  gradcam_explainability: boolean;
  uncertainty_assessment: boolean;
  diagnostic_trace: boolean;
  ask_plantdoc: boolean;
  model_provider: string;
  model_version: string;
  is_production_model: boolean;
}

// ============================================
// Solutions
// ============================================

export type UserIntent = 'understand' | 'identify' | 'manage' | 'prevent' | 'care' | 'recovery' | 'general';
export type SolutionCategory = 'all' | 'understand' | 'identify' | 'manage' | 'prevent' | 'care' | 'saved';

export interface TimestampItem {
  seconds: number;
  label: string;
  time_str: string;
}

export interface SolutionResource {
  id: string;
  diagnosis_id: string | null;
  resource_type: 'video' | 'web_article' | 'extension_guide';
  category: 'understand' | 'identify' | 'manage' | 'prevent' | 'care';
  intent: string;
  title: string;
  description: string | null;
  url: string;
  thumbnail_url: string | null;
  source_name: string;
  channel_or_author: string | null;
  duration_seconds: number | null;
  published_date: string | null;
  relevance_score: number;
  relevance_reasons: string[];
  source_quality_tier: 'university_extension' | 'government' | 'research_org' | 'educational_media' | 'general';
  has_transcript: boolean;
  transcript_summary: string | null;
  key_topics: string[];
  timestamps: TimestampItem[];
  is_saved: boolean;
  user_rating: 'useful' | 'not_useful' | null;
  created_at: string;
}

export interface SolutionDiscoveryResponse {
  diagnosis_id: string | null;
  plant_name: string;
  disease_name: string | null;
  intent: string;
  is_unsupported_plant: boolean;
  primary_query: string;
  search_context: string[];
  categories_count: Record<string, number>;
  top_recommendation: SolutionResource | null;
  resources: SolutionResource[];
  disclaimer: string;
}

export interface AskResourceResponse {
  answer: string;
  sections: { title: string; content: string }[];
  resource_title: string;
  source_name: string;
}

export interface SolutionsAnalyticsResponse {
  total_searches: number;
  total_saved_resources: number;
  top_searched_plants: { plant: string; count: number }[];
  top_searched_diseases: { disease: string; count: number }[];
  recent_searches: {
    plant: string | null;
    disease: string | null;
    intent: string;
    query: string;
    results_count: number;
    created_at: string;
  }[];
}

// ============================================
// Common
// ============================================

export interface ApiError {
  error: {
    code: string;
    message: string;
    details: Record<string, unknown>;
  };
}

export type SeverityCategory = 'healthy_very_mild' | 'mild' | 'moderate' | 'severe';

export const SEVERITY_LABELS: Record<string, string> = {
  healthy_very_mild: 'Healthy',
  mild: 'Mild',
  moderate: 'Moderate',
  severe: 'Severe',
};

export const SEVERITY_COLORS: Record<string, string> = {
  healthy_very_mild: 'severity-healthy',
  mild: 'severity-mild',
  moderate: 'severity-moderate',
  severe: 'severity-severe',
};

export const CONFIDENCE_LABELS: Record<string, string> = {
  HIGH: 'High Confidence',
  MEDIUM: 'Moderate Confidence',
  LOW: 'Low Confidence',
  AMBIGUOUS: 'Ambiguous',
};

export const STATUS_LABELS: Record<string, string> = {
  completed: 'Completed',
  no_plant: 'No Plant Detected',
  unsupported_plant: 'Plant Identified',
  failed: 'Failed',
};
