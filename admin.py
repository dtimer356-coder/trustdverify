from flask import Blueprint, render_template, request, jsonify
from core.ledger import LedgerManager
from datetime import datetime

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

ledger = LedgerManager()

@admin_bp.route('/')
def admin_dashboard():
    """Admin dashboard"""
    certificates = ledger.get_all_certificates()
    stats = ledger.get_statistics()
    
    return render_template('admin.html', 
                         certificates=certificates, 
                         stats=stats,
                         total_certificates=len(certificates))

@admin_bp.route('/api/certificates')
def api_certificates():
    """API endpoint for certificates data"""
    certificates = ledger.get_all_certificates()
    
    # Pagination
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    start = (page - 1) * per_page
    end = start + per_page
    paginated_certs = certificates[start:end]
    
    return jsonify({
        'certificates': paginated_certs,
        'page': page,
        'per_page': per_page,
        'total': len(certificates),
        'total_pages': (len(certificates) + per_page - 1) // per_page
    })

@admin_bp.route('/api/certificate/<certificate_id>')
def api_certificate_detail(certificate_id):
    """API endpoint for certificate details"""
    certificate = ledger.get_certificate(certificate_id)
    if not certificate:
        return jsonify({'error': 'Certificate not found'}), 404
    
    return jsonify(certificate)

@admin_bp.route('/api/certificate/<certificate_id>', methods=['DELETE'])
def api_delete_certificate(certificate_id):
    """API endpoint untuk menghapus certificate dan file terkait"""
    try:
        result = ledger.delete_certificate(certificate_id)
        
        if result['success']:
            return jsonify({
                'success': True,
                'message': result['message'],
                'deleted_files': result['deleted_files'],
                'failed_files': result.get('failed_files', []),
                'certificate_id': certificate_id
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': result['error']
            }), 404
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Failed to delete certificate: {str(e)}'
        }), 500

@admin_bp.route('/api/search')
def api_search():
    """Search certificates"""
    query = request.args.get('q', '')
    if not query:
        return jsonify({'error': 'No search query provided'}), 400
    
    results = ledger.search_certificates(query)
    
    return jsonify({
        'query': query,
        'results': results,
        'count': len(results)
    })

@admin_bp.route('/api/statistics')
def api_statistics():
    """Get system statistics"""
    stats = ledger.get_statistics()
    return jsonify(stats)

@admin_bp.route('/api/ledger/export')
def export_ledger():
    """Export ledger as JSON"""
    certificates = ledger.get_all_certificates()
    
    export_data = {
        'export_date': datetime.utcnow().isoformat(),
        'total_certificates': len(certificates),
        'certificates': certificates
    }
    
    return jsonify(export_data)
