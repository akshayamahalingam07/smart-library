CREATE DATABASE IF NOT EXISTS smart_library;
USE smart_library;

CREATE TABLE IF NOT EXISTS students (
    student_id VARCHAR(20) PRIMARY KEY,
    name       VARCHAR(100) NOT NULL,
    department VARCHAR(100),
    year       INT,
    email      VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS books (
    book_id   VARCHAR(20) PRIMARY KEY,
    title     VARCHAR(200) NOT NULL,
    author    VARCHAR(100),
    available TINYINT(1) NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS transactions (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    student_id  VARCHAR(20) NOT NULL,
    book_id     VARCHAR(20) NOT NULL,
    borrow_date DATE NOT NULL,
    return_date DATE NULL,
    FOREIGN KEY (student_id) REFERENCES students(student_id),
    FOREIGN KEY (book_id) REFERENCES books(book_id)
);

-- Sample data (change or add your own)
INSERT INTO students (student_id, name, department, year, email) VALUES
('STU001', 'Akshaya', 'BCA AI & DS', 3, 'akshaya@example.com'),
('STU002', 'Chandrakumar', 'BCA AI & DS', 3, 'chandrakumar@example.com'),
('STU003', 'Cyrus', 'BCA AI & DS', 3, 'cyrus@example.com'),
('STU004', 'Akash N', 'BCA AI & DS', 3, 'akash@example.com');

INSERT INTO books (book_id, title, author) VALUES
('BK001', 'Python Crash Course', 'Eric Matthes'),
('BK002', 'Database System Concepts', 'Silberschatz'),
('BK003', 'Introduction to Algorithms', 'Cormen'),
('BK004', 'Big Data Analytics', 'Seema Acharya'),
('BK005', 'Artificial Intelligence: A Modern Approach', 'Russell & Norvig'),
('BK006', 'Data Science from Scratch', 'Joel Grus');
