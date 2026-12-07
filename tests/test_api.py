from fastapi.testclient import TestClient
from backend.main import app
from backend.predictor import normalize_url
import pytest

client = TestClient(app)

@pytest.mark.parametrize('value', ['javascript:alert(1)','https://user:pass@example.com','localhost','https://example.com:99999','file:///etc/passwd','https://exa mple.com'])
def test_reject_invalid_url(value):
    with pytest.raises(ValueError): normalize_url(value)

def test_normalization():
    assert normalize_url('EXAMPLE.com/path') == 'https://example.com/path'
    assert normalize_url('https://example.com') == 'https://example.com/'

def test_static_and_health():
    for path in ['/', '/assets/style.css', '/assets/app.js', '/api/health']:
        r=client.get(path)
        assert r.status_code == 200
        assert r.headers['x-content-type-options'] == 'nosniff'
        assert 'content-security-policy' in r.headers

def test_validation():
    assert client.post('/api/analyze', json={'url':''}).status_code == 422
    assert client.post('/api/analyze', json={'url':'file:///tmp/test'}).status_code == 422

def test_real_inference():
    r=client.post('/api/analyze',json={'url':'https://example.com'})
    assert r.status_code==200
    data=r.json()
    assert data['verdict'] in ('Safe','Phishing')
    assert 0 <= data['confidence'] <= 1
    assert 0 <= data['svm_prob'] <= 1
    assert 0 <= data['knn_prob'] <= 1
    assert len(data['threat_matrix']) <= 10
    assert data['url']=='https://example.com/'
    assert data['reputation']['status'] in ('available','unavailable','not_configured')


def test_inference_matches_training_url_format():
    from models.ensemble import model_input_url, ensemble_predict
    assert model_input_url('https://www.google.com/') == 'www.google.com/'
    assert model_input_url('https://maps.google.com/maps?q=x') == 'maps.google.com/maps?q=x'
    assert ensemble_predict('https://www.google.com/')['ensemble_prob'] < 0.5
    assert ensemble_predict('https://www.google.com/maps')['ensemble_prob'] < 0.5

def test_binary_output_and_known_legitimate_urls():
    from models.ensemble import ensemble_predict
    for url in ('https://www.google.com/','https://maps.google.com/maps','https://github.com/','https://www.wikipedia.org/'):
        result = ensemble_predict(url)
        assert result['verdict'] == 'Safe'
        assert 0 <= result['ensemble_prob'] <= 1
    assert ensemble_predict('https://accounts.google.com.login-security-confirm.example.net/verify')['verdict'] == 'Phishing'

