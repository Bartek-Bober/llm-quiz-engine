import pytest
from unittest.mock import Mock, patch, MagicMock
from src.llm_service import OpenRouterClient, get_client, generate_question, evaluate_answer
from src.models import Question, Evaluation

class TestOpenRouterClientInit:
    def test_init_with_explicit_api_key(self):
        client = OpenRouterClient(api_key="test-key-123")
        assert client.api_key == "test-key-123"
        assert client.base_url == "https://openrouter.ai/api/v1"

    @patch.dict('os.environ', {'OPENROUTER_API_KEY': 'env-key-456'})
    def test_init_with_env_variable(self):
        client = OpenRouterClient()
        assert client.api_key == "env-key-456"

    def test_init_without_api_key_raises_error(self):
        with patch.dict('os.environ', {}, clear=True):
            with pytest.raises(ValueError, match="OPENROUTER_API_KEY nie ustawiony"):
                OpenRouterClient()

class TestParseJsonResponse:
    def test_parse_valid_json(self):
        client = OpenRouterClient(api_key="test-key")
        response_content = '{"topic": "Python", "difficulty": "easy", "question_text": "Co to Python?", "hint": "Snake"}'
        result = client._parse_json_response(response_content, Question)
        assert isinstance(result, Question)
        assert result.topic == "Python"

    def test_parse_json_with_extra_text(self):
        client = OpenRouterClient(api_key="test-key")
        response_content = 'Oto odpowiedź: {"topic": "SQL", "difficulty": "medium", "question_text": "SELECT *?", "hint": "WHERE"} Koniec.'
        result = client._parse_json_response(response_content, Question)
        assert result.topic == "SQL"

    def test_parse_none_content_raises_error(self):
        client = OpenRouterClient(api_key="test-key")
        with pytest.raises(ValueError, match="content is None"):
            client._parse_json_response(None, Question)

    def test_parse_invalid_json_raises_error(self):
        client = OpenRouterClient(api_key="test-key")
        response_content = '{"topic": "Python", invalid json'
        with pytest.raises(ValueError, match="Błąd parsowania JSON"):
            client._parse_json_response(response_content, Question)

    def test_parse_json_without_braces_raises_error(self):
        client = OpenRouterClient(api_key="test-key")
        response_content = 'To nie jest JSON!'
        with pytest.raises(ValueError, match="Nie znaleziono JSON"):
            client._parse_json_response(response_content, Question)

class TestGenerateQuestion:
    @patch('httpx.post')
    def test_generate_question_success(self, mock_post):
        mock_response = MagicMock()
        mock_response.json.return_value = {"choices": [{"message": {"content": '{"topic": "Python", "difficulty": "easy", "question_text": "Pytanie?", "hint": "Podpowiedź"}'}}]}
        mock_post.return_value = mock_response
        client = OpenRouterClient(api_key="test-key")
        result = client.generate_question("Python", "easy")
        assert result.topic == "Python"

class TestEvaluateAnswer:
    @patch('httpx.post')
    def test_evaluate_answer_success(self, mock_post):
        mock_response = MagicMock()
        mock_response.json.return_value = {"choices": [{"message": {"content": '{"is_correct": true, "score": 10, "explanation": "Poprawnie!", "correct_answer": "Python", "learning_tip": "Pamiętaj"}'}}]}
        mock_post.return_value = mock_response
        client = OpenRouterClient(api_key="test-key")
        result = client.evaluate_answer("Pytanie?", "Odpowiedź")
        assert result.score == 10

class TestModuleFunctions:
    @patch('src.llm_service.OpenRouterClient')
    def test_get_client_returns_singleton(self, mock_client_class):
        import src.llm_service
        src.llm_service._client = None
        client1 = get_client()
        client2 = get_client()
        assert client1 is client2

# --- TESTY Z ZADANIA 3 (WERYFIKUJĄCE POPRAWKI) ---

class TestOpenRouterClientImprovement:
    def test_model_is_configurable(self):
        client = OpenRouterClient(api_key="test-key", model="openai/gpt-4")
        assert client.model == "openai/gpt-4"

    @patch('httpx.post')
    def test_request_timeout_configuration(self, mock_post):
        mock_response = MagicMock()
        mock_response.json.return_value = {"choices": [{"message": {"content": '{"topic": "Test", "difficulty": "easy", "question_text": "?", "hint": "H"}'}}]}
        mock_post.return_value = mock_response
        client = OpenRouterClient(api_key="test-key", timeout=60.0)
        client.generate_question("Python", "easy")
        assert mock_post.call_args[1]['timeout'] == 60.0

class TestGenerateQuestionImprovement:
    @patch('httpx.post')
    def test_generate_question_validates_topic(self, mock_post):
        client = OpenRouterClient(api_key="test-key")
        with pytest.raises(ValueError):
            client.generate_question("", "easy")
        with pytest.raises(ValueError):
            client.generate_question("Python", "invalid_level")

class TestEvaluateAnswerImprovement:
    @patch('httpx.post')
    def test_evaluate_answer_validates_inputs(self, mock_post):
        client = OpenRouterClient(api_key="test-key")
        with pytest.raises(ValueError):
            client.evaluate_answer("", "Answer")
        with pytest.raises(ValueError):
            client.evaluate_answer("Question", "")

    @patch('httpx.post')
    def test_evaluate_answer_score_validation(self, mock_post):
        mock_response = MagicMock()
        mock_response.json.return_value = {"choices": [{"message": {"content": '{"is_correct": true, "score": 15, "explanation": "OK", "correct_answer": "Ans", "learning_tip": "Tip"}'}}]}
        mock_post.return_value = mock_response
        client = OpenRouterClient(api_key="test-key")
        with pytest.raises(ValueError, match="Score musi być między 0 a 10"):
            client.evaluate_answer("Question", "Answer")