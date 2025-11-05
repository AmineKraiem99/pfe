// src/utils/httpInstance.js
import axios from 'axios';
import { NLP_URL } from '../config';

const instance = axios.create({
  baseURL: NLP_URL || 'http://localhost:5002',
  withCredentials: true
});

instance.interceptors.response.use(undefined, error => {
  if (axios.isCancel(error)) {
    console.log(`request cancelled`);
  }
  // return the server error message if present, otherwise the JS error message
  return Promise.reject(error.response?.data?.error || error.message || error);
});

export default instance;
